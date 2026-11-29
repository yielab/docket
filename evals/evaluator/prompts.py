"""The prompt matrix and the prompt audit (specs/test-framework.md "Prompt matrix").

`run_prompts` runs `docket pod test` per prompt, model and repeat in a throwaway home per model;
`matrix` and `render_matrix` read `prompts.jsonl`; `audit` reads files and git and calls no model.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from collections import defaultdict
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from docket.kernel.home import Home
from docket.kernel.templates import PROMPT_TEMPLATES_DIR
from docket.models.catalog import load_catalog
from docket.teams.blueprints import BUILTIN_BLUEPRINTS
from docket.teams.prompt_tests import PromptTestsError, load_cases
from docket.teams.prompts import PromptError, load_prompt_file
from evals.evaluator.nightly import DEFAULT_MAX_TOKENS, LOCAL_CREDENTIAL
from evals.evaluator.record import docket_commit, scrub
from evals.evaluator.report import TRIALS_FILE
from evals.evaluator.task import TaskError, discover
from evals.evaluator.world import build_world

PROMPTS_FILE = "prompts.jsonl"
MATRIX_FILE = "prompts.md"
SCHEMA = 1
DEFAULT_REPEAT = 3
SHIPPED_ROOT = PROMPT_TEMPLATES_DIR
TASKS_ROOT = Path(__file__).resolve().parents[1] / "tasks"
RUN_CASE = "(run)"
POD_TEST_S = 1800
REPLY_CHARS = 2000
SHA_SHOWN = 12

Line = dict[str, Any]
Progress = Callable[[str], None]


@dataclass(frozen=True)
class ShippedPrompt:
    """One prompt file of a tree; `tests` is the tests file when the prompt names one that exists."""

    layer: str
    name: str
    version: str
    for_role: str
    bytes: int
    tokens: int
    sha256: str
    cases: int
    tests: Path | None
    path: Path

    @property
    def ref(self) -> str:
        return f"{self.layer}/{self.name}"


def shipped_prompts(root: Path = SHIPPED_ROOT) -> list[ShippedPrompt]:
    """Every `<layer>/<name>.md` under *root*, sorted by reference; an unreadable one is skipped."""
    found = []
    for path in sorted(root.glob("*/*.md")):
        try:
            prompt = load_prompt_file(path)
        except PromptError:
            continue
        tests = path.parent / prompt.tests if prompt.tests else None
        tests = tests if tests is not None and tests.is_file() else None
        try:
            cases = len(load_cases(tests)) if tests is not None else 0
        except PromptTestsError:
            cases = 0
        size = len(prompt.text.encode("utf-8"))
        found.append(
            ShippedPrompt(
                prompt.layer,
                prompt.name,
                prompt.version,
                prompt.for_role,
                size,
                size // 4,
                _sha256(prompt.text),
                cases,
                tests,
                path,
            )
        )
    return sorted(found, key=lambda p: p.ref)


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# -- running ----------------------------------------------------------------------------------


def _credential_env(provider: str, base_url: str, named: str | None) -> dict[str, str]:
    """The key variable a provider registration reads: the one named, else a catalog provider's
    own when the environment holds it. A custom endpoint needs none."""
    if named is not None:
        if not os.environ.get(named):
            raise ValueError(f"{named} is not set in the environment")
        return {named: os.environ[named]}
    if base_url:
        return {}
    spec = load_catalog().get(provider)
    names = spec.auth.credentials if spec is not None else ()
    return {n: os.environ[n] for n in names if os.environ.get(n)}


def _error_line(base: Line, reason: str) -> Line:
    return {**base, "case": RUN_CASE, "result": "error", "reason": reason}


def _lines_of(document: Mapping[str, Any], base: Line) -> list[Line]:
    lines = []
    for case in document.get("cases") or []:
        failed_call = case.get("error")
        lines.append(
            {
                **base,
                "sha256": document.get("sha256", base["sha256"]),
                "case": case.get("name", ""),
                "result": "error" if failed_call else case.get("result", "fail"),
                "assertions": case.get("assertions") or [],
                "outputTokens": case.get("outputTokens", 0),
                "reply": str(case.get("reply", ""))[:REPLY_CHARS],
                "toolCalls": case.get("toolCalls") or [],
                **({"reason": str(failed_call)} if failed_call else {}),
            }
        )
    return lines or [_error_line(base, "the document holds no cases")]


def _test_once(world: Any, ref: str, model: str, base: Line) -> list[Line]:
    try:
        done = world.docket(
            "pod",
            "test",
            ref,
            "--model",
            model,
            "--json",
            "--force",
            check=False,
            timeout=POD_TEST_S,
        )
    except subprocess.TimeoutExpired:
        return [_error_line(base, f"docket pod test exceeded {POD_TEST_S} s")]
    try:
        document = json.loads(done.out)
    except ValueError:
        tail = (done.err or done.out).strip()[-300:]
        return [_error_line(base, f"exit {done.code}, no document: {tail}")]
    if not isinstance(document, dict) or done.code not in (0, 1):
        return [_error_line(base, f"exit {done.code}: {str(document)[:300]}")]
    return _lines_of(document, base)


def _seed(directory: Path) -> Path:
    directory.mkdir(parents=True)
    (directory / "README.md").write_text("# prompt matrix\n", encoding="utf-8")
    return directory


def _append(out: Path, lines: Sequence[Line], secrets: tuple[str, ...]) -> None:
    with (out / PROMPTS_FILE).open("a", encoding="utf-8") as sink:
        for line in lines:
            sink.write(json.dumps(scrub(line, secrets), sort_keys=True) + "\n")


def run_prompts(
    refs: Sequence[str],
    models: Sequence[str],
    out: Path,
    *,
    repeat: int = DEFAULT_REPEAT,
    root: Path = SHIPPED_ROOT,
    base_url: str = "",
    credential_env: str | None = None,
    max_tokens: int = DEFAULT_MAX_TOKENS,
    progress: Progress | None = None,
) -> list[Line]:
    """Run each of *refs* (default every prompt of *root* that has tests) on each `provider/model`
    *repeat* times into `out/prompts.jsonl`, write `prompts.md` and return the lines."""
    prompts = {p.ref: p for p in shipped_prompts(root)}
    wanted = list(refs) or [ref for ref, p in prompts.items() if p.tests is not None]
    unknown = [r for r in wanted if r not in prompts]
    if unknown:
        raise ValueError(f"no prompt {', '.join(unknown)} under {root}")
    out = out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    (out / PROMPTS_FILE).write_text("", encoding="utf-8")
    commit, everything = docket_commit(), []
    for spec in models:
        provider, _, model = spec.partition("/")
        if not provider or not model:
            raise ValueError(f"--model {spec!r} is not provider/model")
        keys = _credential_env(provider, base_url, credential_env)
        scratch = Path(tempfile.mkdtemp(prefix="prompts-", dir=out))
        try:
            world = build_world(
                scratch / "world",
                seed=_seed(scratch / "seed"),
                provider=provider,
                model=model,
                max_tokens=max_tokens,
                isolation=False,
                base_url=base_url,
                credential=LOCAL_CREDENTIAL if base_url and not keys else "",
                credential_env=keys,
            )
            if root != SHIPPED_ROOT:
                shutil.copytree(root, Home(world.home).prompts_dir, dirs_exist_ok=True)
            for ref in wanted:
                for n in range(1, repeat + 1):
                    base: Line = {
                        "prompt": ref,
                        "sha256": prompts[ref].sha256,
                        "model": spec,
                        "repeat": n,
                        "docket_commit": commit,
                        "schema": SCHEMA,
                    }
                    lines = _test_once(world, ref, spec, base)
                    _append(out, lines, tuple(keys.values()))
                    everything += lines
                    if progress is not None:
                        passed = sum(1 for x in lines if x["result"] == "pass")
                        progress(f"{ref} {spec} repeat {n}: {passed}/{len(lines)} cases pass")
        finally:
            shutil.rmtree(scratch, ignore_errors=True)
    (out / MATRIX_FILE).write_text(render_matrix(read_lines(out)), encoding="utf-8")
    return everything


# -- reading ----------------------------------------------------------------------------------


def read_lines(run: Path) -> list[Line]:
    """The lines of a prompts run directory, or of its `prompts.jsonl`."""
    file = run / PROMPTS_FILE if run.is_dir() else run
    text = file.read_text(encoding="utf-8")
    return [json.loads(line) for line in text.splitlines() if line.strip()]


@dataclass
class Cell:
    """The repeats of one case on one model."""

    lines: list[Line] = field(default_factory=list)

    @property
    def passes(self) -> int:
        return sum(1 for x in self.lines if x["result"] == "pass")

    @property
    def total(self) -> int:
        return len(self.lines)

    def __str__(self) -> str:
        return f"{self.passes}/{self.total}"


def matrix(lines: Sequence[Line]) -> tuple[list[str], dict[tuple[str, str], dict[str, Cell]]]:
    """`(models, {(prompt, case): {model: Cell}})`, both sorted."""
    models = sorted({str(x["model"]) for x in lines})
    rows: dict[tuple[str, str], dict[str, Cell]] = defaultdict(lambda: defaultdict(Cell))
    for line in lines:
        rows[(str(line["prompt"]), str(line["case"]))][str(line["model"])].lines.append(line)
    return models, {key: dict(rows[key]) for key in sorted(rows)}


def render_matrix(lines: Sequence[Line]) -> str:
    """`prompts.md`: a row per `prompt / case`, a column per model, a cell `passes/N`."""
    models, rows = matrix(lines)
    head = "| prompt / case | " + " | ".join(models) + " |"
    rule = "|---|" + "---|" * len(models)
    body = [
        f"| {prompt} / {case} | "
        + " | ".join(str(cells[m]) if m in cells else "-" for m in models)
        + " |"
        for (prompt, case), cells in rows.items()
    ]
    commits = sorted({str(x.get("docket_commit", "")) for x in lines} - {""})
    title = f"# Prompt matrix\n\ncommit {', '.join(commits) or 'unknown'}; a cell is passes/repeats.\n\n"
    return title + "\n".join([head, rule, *body]) + "\n"


# -- audit ------------------------------------------------------------------------------------


@dataclass
class Audit:
    """What `prompt-audit` prints: the inventory and, with a base, the changed prompts with the
    suites that use their role; with a prompts run, the last result per model."""

    prompts: list[ShippedPrompt]
    untested: list[ShippedPrompt] = field(default_factory=list)
    changed: list[tuple[ShippedPrompt, tuple[str, ...]]] = field(default_factory=list)
    base_commit: str | None = None
    note: str = ""
    last: dict[str, dict[str, str]] = field(default_factory=dict)
    run_name: str = ""


def commit_of(run: Path) -> str | None:
    """The first `docket_commit` a run's records name, from `trials.jsonl` or `prompts.jsonl`."""
    for name in (TRIALS_FILE, PROMPTS_FILE):
        file = run / name
        if file.is_file():
            for line in file.read_text(encoding="utf-8").splitlines():
                found = json.loads(line).get("docket_commit") if line.strip() else None
                if found and found != "unknown":
                    return str(found)
    return None


def _changed_files(root: Path, commit: str) -> set[Path] | str:
    """Paths under *root* that differ between *commit* and `HEAD`, or a reason git gave none."""
    done = subprocess.run(
        ["git", "-C", str(root), "diff", "--name-only", "--relative", commit, "HEAD", "--", "."],
        capture_output=True,
        text=True,
        check=False,
    )
    if done.returncode != 0:
        return done.stderr.strip().splitlines()[-1] if done.stderr.strip() else "git failed"
    return {Path(p) for p in done.stdout.splitlines() if p}


def suites_using(role: str, tasks_root: Path = TASKS_ROOT) -> tuple[str, ...]:
    """The suites with a task whose blueprint holds *role*; a `for: any` prompt names every suite."""
    try:
        tasks = discover(tasks_root, None)
    except TaskError:
        return ()
    found = set()
    for task in tasks:
        blueprint = BUILTIN_BLUEPRINTS.get(task.spec.pod.blueprint)
        if blueprint is not None and (role == "any" or role in blueprint.roles):
            found.add(task.spec.suite)
    return tuple(sorted(found))


def _last_results(
    lines: Sequence[Line], prompts: Sequence[ShippedPrompt]
) -> dict[str, dict[str, str]]:
    """`{prompt: {model: "pass (2/3)"}}`: the last repeat's verdict and the repeats that passed."""
    by_hash = {p.ref: p.sha256 for p in prompts}
    grouped: dict[tuple[str, str], dict[int, list[Line]]] = defaultdict(lambda: defaultdict(list))
    for line in lines:
        grouped[(str(line["prompt"]), str(line["model"]))][int(line["repeat"])].append(line)
    found: dict[str, dict[str, str]] = {}
    for (prompt, model), repeats in sorted(grouped.items()):
        verdicts = {n: all(x["result"] == "pass" for x in rows) for n, rows in repeats.items()}
        last = max(verdicts)
        stale = by_hash.get(prompt, "") not in ("", repeats[last][0].get("sha256", ""))
        text = f"{'pass' if verdicts[last] else 'fail'} ({sum(verdicts.values())}/{len(verdicts)})"
        found.setdefault(prompt, {})[model] = text + (" text changed since" if stale else "")
    return found


def audit(
    root: Path = SHIPPED_ROOT,
    *,
    base: Path | None = None,
    prompts_run: Path | None = None,
    tasks_root: Path = TASKS_ROOT,
) -> Audit:
    """The inventory of *root*; with *base* the prompts changed since its commit, with *prompts_run*
    the last result per model."""
    found = shipped_prompts(root)
    result = Audit(found, [p for p in found if p.tests is None])
    if base is not None:
        commit = commit_of(base)
        result.base_commit = commit
        if commit is None:
            result.note = f"{base} names no docket_commit: nothing compared"
        else:
            files = _changed_files(root, commit)
            if isinstance(files, str):
                result.note = f"cannot compare with {commit[:SHA_SHOWN]}: {files}"
            else:
                for prompt in found:
                    own = {prompt.path.relative_to(root)}
                    if prompt.tests is not None:
                        own.add(prompt.tests.relative_to(root))
                    if own & files:
                        result.changed.append((prompt, suites_using(prompt.for_role, tasks_root)))
    if prompts_run is not None:
        result.run_name = prompts_run.name
        result.last = _last_results(read_lines(prompts_run), found)
    return result


def render_audit(report: Audit, root: Path = SHIPPED_ROOT) -> str:
    """The audit as the text `prompt-audit` prints."""
    head = ["layer", "name", "version", "bytes", "~tokens", "sha256", "cases"]
    rows = [
        [
            p.layer,
            p.name,
            p.version,
            str(p.bytes),
            str(p.tokens),
            p.sha256[:SHA_SHOWN],
            str(p.cases),
        ]
        for p in report.prompts
    ]
    widths = [max(len(r[i]) for r in [head, *rows]) for i in range(len(head))]
    table = [
        "  ".join(c.ljust(w) for c, w in zip(r, widths, strict=True)).rstrip()
        for r in [head, *rows]
    ]
    out = [f"{len(report.prompts)} prompts under {root.name}/", *table, ""]
    out.append(f"no tests file ({len(report.untested)}):")
    out += [f"  {p.ref}" for p in report.untested] or ["  none"]
    if report.base_commit is not None or report.note:
        out.append("")
        if report.note:
            out.append(report.note)
        else:
            out.append(
                f"changed since {str(report.base_commit)[:SHA_SHOWN]} ({len(report.changed)}):"
            )
            out += [
                f"  {p.ref}  suites: {', '.join(suites) or 'none'}" for p, suites in report.changed
            ] or ["  none"]
    if report.last:
        out += ["", f"last result per model ({report.run_name}):"]
        for ref, models in report.last.items():
            out.append(f"  {ref}  " + "; ".join(f"{m} {text}" for m, text in models.items()))
    return "\n".join(out) + "\n"
