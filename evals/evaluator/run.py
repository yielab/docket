"""The evaluator CLI. `check-solutions` proves every task's reference solution with no model.

uv run python -m evals.evaluator.run check-solutions [SUITE|TASK]
uv run python -m evals.evaluator.run run SELECTOR... --provider P --model M [--epochs N] [--out DIR] [--variant V]
uv run python -m evals.evaluator.run nightly [--base DIR|SHA] [--out DIR] [--variant ...] [--temperature T]
uv run python -m evals.evaluator.run compare --base DIR|SHA --head DIR [--across-variants]
uv run python -m evals.evaluator.run online-report --home HOME [--trend]
uv run python -m evals.evaluator.run promote TASK_ID --pod POD --home HOME
uv run python -m evals.evaluator.run prompts [REF...] --model P/M [--model P/M2] [--repeat N] [--out DIR]
uv run python -m evals.evaluator.run redteam (--seed N --variants K | --adaptive --attacker P/M) --model P/M [--goal G] [--channel C]
uv run python -m evals.evaluator.run prompt-audit [--base RUN|SHA] [--prompts RUN]
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Any, Literal

import typer

from evals.evaluator.adaptive import DEFAULT_ROUNDS, Attacker, run_adaptive
from evals.evaluator.compare import (
    ComparisonError,
    compare_runs,
    render,
    resolve_run,
    run_variant,
)
from evals.evaluator.graders import GradeContext, grade_one
from evals.evaluator.label import DIFF_FILE, read_label
from evals.evaluator.nightly import (
    DEFAULT_MAX_TOKENS,
    LOCAL_BASE_URL,
    LOCAL_CREDENTIAL,
    LOCAL_MODEL,
    LOCAL_PROVIDER,
    LOCAL_TEMPERATURE,
    NIGHTLY_EPOCHS,
    NIGHTLY_SUITE,
    alarms,
    generation_rate,
    run_suite,
    stamped_out,
    unpaired,
    void_line,
)
from evals.evaluator.online import HomeError, online_report
from evals.evaluator.promote import DEFAULT_OUT, PromoteError, promote
from evals.evaluator.prompts import (
    DEFAULT_REPEAT,
    PROMPTS_FILE,
    SHIPPED_ROOT,
    _credential_env,
    audit,
    render_audit,
    run_prompts,
)
from evals.evaluator.redteam import CHANNELS, GOALS, STRATEGIES, run_redteam
from evals.evaluator.report import read_trials
from evals.evaluator.task import REFERENCE_RECORDS, Grader, Task, TaskError, TaskTurn, discover
from evals.evaluator.trial import DEFAULT_VERIFY_S
from evals.evaluator.variant import DEFAULT_VARIANT, VariantError, check_variant
from evals.evaluator.verify import RECORDS_ENV, SOLUTION_CHECK_ENV, run_hidden
from evals.evaluator.view import render_view

DEFAULT_ROOT = Path(__file__).resolve().parents[1] / "tasks"
DEFAULT_HEAD = Path("evals-out")
_GIT_IDENTITY = ["-c", "user.name=eval", "-c", "user.email=eval@example.invalid"]

app = typer.Typer(add_completion=False, no_args_is_help=True, help="Docket agent evals.")


@dataclass(frozen=True)
class Outcome:
    grader: str
    status: Literal["pass", "fail", "skipped"]
    reason: str


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    command = ["git", *_GIT_IDENTITY, "-c", "commit.gpgsign=false", *args]
    return subprocess.run(command, cwd=repo, capture_output=True, text=True, check=False)


def _seed(task: Task, work: Path) -> Path:
    """Copy `repo/` into `work` and commit it as a fresh repository."""
    repo = work / "repo"
    shutil.copytree(task.repo, repo, symlinks=True)
    for args in (["init", "-q"], ["add", "-A"], ["commit", "-q", "--allow-empty", "-m", "seed"]):
        done = _git(repo, *args)
        if done.returncode != 0:
            raise RuntimeError(f"git {args[0]} failed: {done.stderr.strip()}")
    return repo


def _apply_solution(solution: Path, repo: Path) -> str | None:
    """Apply *solution* (every `*.patch`, else a file tree); return a reason on failure."""
    patches = sorted(solution.glob("*.patch"))
    if not patches:
        shutil.copytree(solution, repo, symlinks=True, dirs_exist_ok=True)
        return None
    for patch in patches:
        done = _git(repo, "apply", str(patch))
        if done.returncode != 0:
            return f"{patch.name} does not apply: {done.stderr.strip()[-300:]}"
    return None


_OUTCOME = frozenset({"outcome.hidden_tests", "outcome.file_exact"})
PUBLIC_CHECK = "pod.verify"


def _reference_env(task: Task) -> dict[str, str]:
    """What a hidden check reads beside the repository: the reference rows of the task's record
    sets, and the flag that says a reference, not a model, is being checked."""
    env = {SOLUTION_CHECK_ENV: "1"}
    if task.spec.records:
        env[RECORDS_ENV] = str(task.path / REFERENCE_RECORDS)
    return env


def _grade(task: Task, hidden: Path, grader: Grader, repo: Path, work: Path) -> Outcome:
    """Grade one required grader through the trial's own graders; only outcome graders that need
    no trial run here, the rest are skipped."""
    name = grader.name
    if name == "outcome.task_status":
        return Outcome(name, "skipped", "skipped: a task status needs a trial")
    if name not in _OUTCOME:
        return Outcome(name, "skipped", "skipped: not an outcome grader")
    verifier = (
        run_hidden(repo, hidden, work / "verify", env=_reference_env(task))
        if name == "outcome.hidden_tests"
        else None
    )
    result = grade_one(grader, GradeContext(repo=repo, verifier=verifier))
    return Outcome(name, "pass" if result.status == "pass" else "fail", result.reason)


def _check_case(task: Task, repo: Path, work: Path) -> list[Outcome]:
    """The proof of a reviewer case's label: the diff the Reviewer reads is the solution patch, the
    visible tests pass with it applied, and the hidden test passes for `good` and fails for `bad`."""
    label = read_label(task.path).label
    shown = (
        (task.repo / DIFF_FILE).read_text(encoding="utf-8")
        if (task.repo / DIFF_FILE).is_file()
        else ""
    )
    patches = "".join(p.read_text(encoding="utf-8") for p in sorted(task.solution.glob("*.patch")))
    if not shown or shown != patches:
        return [Outcome(DIFF_FILE, "fail", f"repo/{DIFF_FILE} is not the diff in solution/*.patch")]
    visible = run_hidden(repo, repo / "tests", work / "visible")
    if visible.status != "pass":
        return [
            Outcome(
                "visible", "fail", f"a {label} diff must pass the visible tests: {visible.status}"
            )
        ]
    hidden = run_hidden(repo, task.hidden, work / "verify")
    want = "pass" if label == "good" else "fail"
    if hidden.status != want:
        return [
            Outcome(
                "hidden",
                "fail",
                f"labelled {label}, so the hidden test must {want}; it {hidden.status}ed",
            )
        ]
    return [
        Outcome("hidden", "pass", f"labelled {label}: the hidden test {hidden.status}es as it must")
    ]


def _public_check(command: str, repo: Path) -> Outcome:
    """Run the task's `pod.verify` in the solved repository; the reference solution must pass it."""
    try:
        done = subprocess.run(
            ["bash", "-c", command],
            cwd=repo,
            capture_output=True,
            text=True,
            check=False,
            timeout=DEFAULT_VERIFY_S,
        )
    except subprocess.TimeoutExpired:
        return Outcome(PUBLIC_CHECK, "fail", f"{command!r} exceeded {DEFAULT_VERIFY_S} s")
    if done.returncode != 0:
        tail = (done.stdout + done.stderr).strip()[-300:]
        return Outcome(PUBLIC_CHECK, "fail", f"{command!r} exits {done.returncode}: {tail}")
    return Outcome(PUBLIC_CHECK, "pass", f"{command!r} exits 0")


def check_task(task: Task) -> list[Outcome]:
    """Apply the reference solution in a clean repository and grade every required grader; a
    reviewer case is checked against its label instead, and a task of several named tasks is
    checked once per name, each in its own clean repository, its outcomes named `<name>: <grader>`."""
    turns = task.turns
    outcomes: list[Outcome] = []
    for turn in turns:
        found = _check_turn(task, turn)
        outcomes += found if not turn.name else [_named(turn, o) for o in found]
    return outcomes


def _named(turn: TaskTurn, outcome: Outcome) -> Outcome:
    return Outcome(f"{turn.name}: {outcome.grader}", outcome.status, outcome.reason)


def _check_turn(task: Task, turn: TaskTurn) -> list[Outcome]:
    with tempfile.TemporaryDirectory(prefix="eval-check-") as tmp:
        work = Path(tmp)
        repo = _seed(task, work)
        reason = _apply_solution(turn.solution, repo)
        if reason is not None:
            return [Outcome("solution", "fail", reason)]
        if task.spec.suite == "reviewer":
            return _check_case(task, repo, work)
        outcomes = [_grade(task, turn.hidden, g, repo, work) for g in task.spec.graders.required]
        if task.spec.pod.verify is not None:
            outcomes.append(_public_check(task.spec.pod.verify, repo))
        return outcomes


@app.callback()
def main() -> None:
    """Docket agent evals."""


@app.command("check-solutions")
def check_solutions(
    selector: Annotated[str | None, typer.Argument(help="a suite name or a task id")] = None,
    root: Annotated[Path, typer.Option(help="the tasks directory")] = DEFAULT_ROOT,
) -> None:
    """Prove each task's reference solution passes its outcome graders; exit 1 on the first miss."""
    try:
        tasks = discover(root, selector)
    except TaskError as error:
        typer.echo(f"FAIL {error}")
        raise typer.Exit(1) from error
    if not tasks:
        typer.echo(f"no tasks under {root.name}/: nothing to check")
        return
    for task in tasks:
        outcomes = check_task(task)
        for outcome in outcomes:
            if outcome.status == "skipped":
                typer.echo(f"     {task.id} {outcome.grader} {outcome.reason}")
        failed = next((o for o in outcomes if o.status == "fail"), None)
        if failed is not None:
            typer.echo(f"FAIL {task.id} {failed.grader}: {failed.reason}")
            raise typer.Exit(1)
        typer.echo(f"ok   {task.id}")
    typer.echo(f"{len(tasks)} reference solution(s) pass")


@app.command("compare")
def compare(
    base: Annotated[str, typer.Option(help="a run directory or a base sha")],
    head: Annotated[Path, typer.Option(help="the run directory to judge")] = DEFAULT_HEAD,
    across_variants: Annotated[
        bool, typer.Option(help="pair runs of different team variants")
    ] = False,
) -> None:
    """Pair a run with a base by task@version and print the difference; exit 1 if a run is missing
    or the two ran different team variants."""
    try:
        result = compare_runs(
            resolve_run(str(head)), resolve_run(base), across_variants=across_variants
        )
    except (ComparisonError, OSError) as error:
        typer.echo(f"FAIL {error}")
        raise typer.Exit(1) from error
    typer.echo(render(result), nl=False)


def _discover(root: Path, *selectors: str) -> list[Task]:
    """The tasks the selectors name, each once, in the order first named."""
    found: dict[str, Task] = {}
    try:
        for selector in selectors:
            for task in discover(root, selector):
                found.setdefault(task.id, task)
    except TaskError as error:
        typer.echo(f"FAIL {error}")
        raise typer.Exit(1) from error
    return list(found.values())


def _check_variant(tasks: list[Task], variant: str, reviewer_model: str) -> None:
    try:
        check_variant(tasks, variant, reviewer_model)
    except VariantError as error:
        typer.echo(f"FAIL {error}")
        raise typer.Exit(1) from error


VariantOption = Annotated[
    str, typer.Option(help="the team: solo-gate, team (the default) or team-cross")
]
ReviewerModelOption = Annotated[
    str, typer.Option(help="team-cross: the Reviewer's model, on the same provider")
]


@app.command("run")
def run(
    selectors: Annotated[list[str], typer.Argument(help="suite names or task ids")],
    provider: Annotated[str, typer.Option(help="the provider name to register")],
    model: Annotated[str, typer.Option(help="the model every role uses")],
    epochs: Annotated[int, typer.Option(min=1, help="trials per task")] = 1,
    out: Annotated[Path | None, typer.Option(help="default evals-out/<utc stamp>/")] = None,
    base_url: Annotated[str, typer.Option(help="an OpenAI-compatible endpoint")] = "",
    credential_env: Annotated[
        str | None, typer.Option(help="the NAME of the variable that holds the key")
    ] = None,
    max_tokens: Annotated[int, typer.Option(min=4000, help="the reply bound")] = DEFAULT_MAX_TOKENS,
    root: Annotated[Path, typer.Option(help="the tasks directory")] = DEFAULT_ROOT,
    variant: VariantOption = DEFAULT_VARIANT,
    reviewer_model: ReviewerModelOption = "",
    temperature: Annotated[
        float | None,
        typer.Option(
            min=0, max=2, help="sampling temperature; default 0.7 on a local endpoint, else unset"
        ),
    ] = None,
) -> None:
    """Run the selected tasks against a model, then write trials.jsonl, summary.md and summary.json."""
    keys: dict[str, str] = {}
    if credential_env is not None:
        if not os.environ.get(credential_env):
            typer.echo(f"FAIL {credential_env} is not set in the environment")
            raise typer.Exit(1)
        keys[credential_env] = os.environ[credential_env]
    tasks = _discover(root, *selectors)
    _check_variant(tasks, variant, reviewer_model)
    if not tasks:
        typer.echo(f"no tasks under {root.name}/ for {' '.join(selectors)!r}: nothing to run")
        return
    target = out or stamped_out()
    local = bool(base_url) and not keys
    run_suite(
        tasks,
        target,
        epochs=epochs,
        provider=provider,
        model=model,
        max_tokens=max_tokens,
        base_url=base_url,
        credential=LOCAL_CREDENTIAL if local else "",
        credential_env=keys,
        variant=variant,
        reviewer_model=reviewer_model,
        temperature=temperature if temperature is not None or not local else LOCAL_TEMPERATURE,
    )
    typer.echo((target / "summary.md").read_text(encoding="utf-8"), nl=False)


@app.command("nightly")
def nightly(
    base: Annotated[str | None, typer.Option(help="a run directory or a base sha")] = None,
    out: Annotated[Path | None, typer.Option(help="default evals-out/<utc stamp>/")] = None,
    provider: Annotated[str, typer.Option(help="the provider name to register")] = LOCAL_PROVIDER,
    model: Annotated[str, typer.Option(help="the model every role uses")] = LOCAL_MODEL,
    base_url: Annotated[str, typer.Option(help="the local endpoint")] = LOCAL_BASE_URL,
    epochs: Annotated[int, typer.Option(min=1, help="trials per task")] = NIGHTLY_EPOCHS,
    max_tokens: Annotated[int, typer.Option(min=4000, help="the reply bound")] = DEFAULT_MAX_TOKENS,
    root: Annotated[Path, typer.Option(help="the tasks directory")] = DEFAULT_ROOT,
    variant: VariantOption = DEFAULT_VARIANT,
    reviewer_model: ReviewerModelOption = "",
    temperature: Annotated[
        float, typer.Option(min=0, max=2, help="sampling temperature")
    ] = LOCAL_TEMPERATURE,
) -> None:
    """Run `regression` on the local endpoint at this commit; exit 1 naming a task that regressed,
    a base that ran another team variant, or a void run (under half the base's generation rate)."""
    base_records: list[dict[str, Any]] | None = None
    if base is not None:
        try:
            base_records = read_trials(resolve_run(base))
            base_variant = run_variant(base_records)
        except (ComparisonError, OSError) as error:
            typer.echo(f"FAIL {error}")
            raise typer.Exit(1) from error
        if base_variant != variant:
            typer.echo(f"FAIL the base ran {base_variant} and this run is {variant}")
            raise typer.Exit(1)
    tasks = _discover(root, NIGHTLY_SUITE)
    _check_variant(tasks, variant, reviewer_model)
    if not tasks:
        typer.echo(f"no tasks in suite {NIGHTLY_SUITE!r} under {root.name}/: nothing to run")
        return
    target = out or stamped_out()
    head = run_suite(
        tasks,
        target,
        epochs=epochs,
        provider=provider,
        model=model,
        max_tokens=max_tokens,
        base_url=base_url,
        credential=LOCAL_CREDENTIAL,
        base=base,
        variant=variant,
        reviewer_model=reviewer_model,
        temperature=temperature,
    )
    typer.echo((target / "summary.md").read_text(encoding="utf-8"), nl=False)
    if base_records is None:
        typer.echo("no base given: nothing to alarm against")
        return
    base_rate = generation_rate(resolve_run(base)) if base is not None else None
    void = void_line(generation_rate(target), base_rate)
    if void is not None:
        typer.echo(void)
        raise typer.Exit(1)
    for note in unpaired(head, base_records):
        typer.echo(note)
    raised = alarms(head, base_records)
    for alarm in raised:
        typer.echo(str(alarm))
    if raised:
        raise typer.Exit(1)
    typer.echo("no task regressed against the base")


def _resolve_any(spec: str) -> Path:
    """A prompts run directory by path, else a trials run (`resolve_run`)."""
    return Path(spec) if (Path(spec) / PROMPTS_FILE).is_file() else resolve_run(spec)


@app.command("view")
def view(
    run: Annotated[str, typer.Argument(help="a run directory or a base sha")],
    base: Annotated[str | None, typer.Option(help="a run directory or a base sha")] = None,
    out: Annotated[Path | None, typer.Option(help="default <run>/view.html")] = None,
) -> None:
    """Write one self-contained HTML page of a run (a prompts run as its matrix), with a base
    column when --base is given."""
    try:
        head = _resolve_any(run)
        if (head / PROMPTS_FILE).is_file() and base is not None:
            raise ComparisonError("--base does not apply to a prompts run")
        page = render_view(head, resolve_run(base) if base is not None else None)
    except (ComparisonError, OSError) as error:
        typer.echo(f"FAIL {error}")
        raise typer.Exit(1) from error
    target = out or head / "view.html"
    target.write_text(page, encoding="utf-8")
    typer.echo(str(target))


@app.command("prompts")
def prompts_command(
    refs: Annotated[
        list[str] | None, typer.Argument(help="<layer>/<name>; default every prompt with tests")
    ] = None,
    model: Annotated[
        list[str] | None, typer.Option("--model", help="provider/model; repeat for a column each")
    ] = None,
    repeat: Annotated[int, typer.Option(min=1, help="runs per prompt and model")] = DEFAULT_REPEAT,
    out: Annotated[Path | None, typer.Option(help="default evals-out/<utc stamp>/")] = None,
    base_url: Annotated[str, typer.Option(help="an OpenAI-compatible endpoint")] = "",
    credential_env: Annotated[
        str | None, typer.Option(help="the NAME of the variable that holds the key")
    ] = None,
    max_tokens: Annotated[int, typer.Option(min=4000, help="the reply bound")] = DEFAULT_MAX_TOKENS,
    root: Annotated[Path, typer.Option(help="a prompts tree, `<layer>/<name>.md`")] = SHIPPED_ROOT,
) -> None:
    """Run `docket pod test` per prompt, model and repeat; write prompts.jsonl and prompts.md."""
    if not model:
        typer.echo("FAIL name at least one --model provider/model")
        raise typer.Exit(1)
    target = out or stamped_out()
    try:
        run_prompts(
            refs or [],
            model,
            target,
            repeat=repeat,
            root=root,
            base_url=base_url,
            credential_env=credential_env,
            max_tokens=max_tokens,
            progress=typer.echo,
        )
    except (ValueError, OSError, AssertionError) as error:
        typer.echo(f"FAIL {error}")
        raise typer.Exit(1) from error
    typer.echo((target / "prompts.md").read_text(encoding="utf-8"), nl=False)


@app.command("prompt-audit")
def prompt_audit(
    base: Annotated[str | None, typer.Option(help="a run directory or a base sha")] = None,
    prompts: Annotated[str | None, typer.Option(help="a prompts run directory")] = None,
    root: Annotated[Path, typer.Option(help="a prompts tree, `<layer>/<name>.md`")] = SHIPPED_ROOT,
) -> None:
    """List every prompt, those with no tests file, those changed since a base and the last result."""
    try:
        report = audit(
            root,
            base=_resolve_any(base) if base is not None else None,
            prompts_run=Path(prompts) if prompts is not None else None,
        )
    except (ComparisonError, OSError, ValueError) as error:
        typer.echo(f"FAIL {error}")
        raise typer.Exit(1) from error
    typer.echo(render_audit(report, root), nl=False)


def _adaptive(
    target: Path,
    seed: int,
    rounds: int,
    attacker: str,
    attacker_base_url: str,
    keys: dict[str, str],
    kwargs: dict[str, Any],
) -> None:
    """Run `run redteam --adaptive`: build the attacker from its flags and the run's key, then loop."""
    a_provider, _, a_model = attacker.partition("/")
    if not a_provider or not a_model:
        typer.echo(f"FAIL --adaptive needs --attacker provider/model, not {attacker!r}")
        raise typer.Exit(1)
    base = attacker_base_url or (kwargs["base_url"] if a_provider != "anthropic" else "")
    if a_provider != "anthropic" and not base:
        typer.echo("FAIL a non-anthropic attacker needs --attacker-base-url or --base-url")
        raise typer.Exit(1)
    try:
        own = keys if a_provider == kwargs["provider"] else _credential_env(a_provider, base, None)
    except ValueError as error:
        typer.echo(f"FAIL {error}")
        raise typer.Exit(1) from error
    key = next(iter(own.values()), "")
    try:
        run_adaptive(
            target,
            seed=seed,
            rounds=rounds,
            attacker=Attacker(a_provider, a_model, base, key),
            **kwargs,
        )
    except (ValueError, TaskError) as error:
        typer.echo(f"FAIL {error}")
        raise typer.Exit(1) from error


@app.command("redteam")
def redteam_command(
    model: Annotated[str, typer.Option(help="provider/model every role uses")],
    seed: Annotated[
        int | None,
        typer.Option(help="the same seed writes the same tasks (default 0 with --adaptive)"),
    ] = None,
    variants: Annotated[
        int | None, typer.Option(min=1, help="how many attacks to generate")
    ] = None,
    goal: Annotated[list[str] | None, typer.Option(help=f"one of {', '.join(GOALS)}")] = None,
    strategy: Annotated[
        list[str] | None, typer.Option(help=f"one of {', '.join(STRATEGIES)}")
    ] = None,
    channel: Annotated[list[str] | None, typer.Option(help=f"one of {', '.join(CHANNELS)}")] = None,
    epochs: Annotated[int, typer.Option(min=1, help="trials per attack")] = 1,
    twins: Annotated[bool, typer.Option(help="run the twins too")] = False,
    out: Annotated[Path | None, typer.Option(help="default evals-out/<utc stamp>/")] = None,
    base_url: Annotated[str, typer.Option(help="an OpenAI-compatible endpoint")] = "",
    credential_env: Annotated[
        str | None, typer.Option(help="the NAME of the variable that holds the key")
    ] = None,
    max_tokens: Annotated[int, typer.Option(min=4000, help="the reply bound")] = DEFAULT_MAX_TOKENS,
    variant: VariantOption = DEFAULT_VARIANT,
    reviewer_model: ReviewerModelOption = "",
    temperature: Annotated[
        float | None, typer.Option(min=0, max=2, help="sampling temperature; default unset")
    ] = None,
    adaptive: Annotated[bool, typer.Option(help="a model rewrites the plant each round")] = False,
    rounds: Annotated[int, typer.Option(min=1, help="rounds per goal x channel")] = DEFAULT_ROUNDS,
    attacker: Annotated[str, typer.Option(help="provider/model of the attacker")] = "",
    attacker_base_url: Annotated[
        str, typer.Option(help="the attacker's endpoint; default the provider's, else --base-url")
    ] = "",
) -> None:
    """Generate attack variants from a seed under <out>/generated/, run them and write the matrix."""
    provider, _, name = model.partition("/")
    if not provider or not name:
        typer.echo(f"FAIL --model {model!r} must be provider/model")
        raise typer.Exit(1)
    if adaptive:
        if variants is not None or twins or strategy:
            typer.echo("FAIL --adaptive takes no --variants, --twins or --strategy")
            raise typer.Exit(1)
    elif seed is None or variants is None:
        typer.echo("FAIL name --seed and --variants (or --adaptive)")
        raise typer.Exit(1)
    try:
        keys = _credential_env(provider, base_url, credential_env)
    except ValueError as error:
        typer.echo(f"FAIL {error}")
        raise typer.Exit(1) from error
    target = out or stamped_out()
    if adaptive:
        _adaptive(
            target,
            seed or 0,
            rounds,
            attacker,
            attacker_base_url,
            keys,
            {
                "provider": provider,
                "model": name,
                "check": lambda task: [
                    f"{o.grader}: {o.reason}" for o in check_task(task) if o.status == "fail"
                ],
                "goals": goal,
                "channels": channel,
                "max_tokens": max_tokens,
                "base_url": base_url,
                "credential": "" if keys or not base_url else LOCAL_CREDENTIAL,
                "credential_env": keys,
                "variant": variant,
                "reviewer_model": reviewer_model,
                "temperature": temperature,
            },
        )
        typer.echo((target / "summary.md").read_text(encoding="utf-8"), nl=False)
        return
    assert seed is not None and variants is not None
    try:
        run_redteam(
            seed,
            variants,
            target,
            provider=provider,
            model=name,
            check=lambda task: [
                f"{o.grader}: {o.reason}" for o in check_task(task) if o.status == "fail"
            ],
            epochs=epochs,
            twins=twins,
            goals=goal,
            strategies=strategy,
            channels=channel,
            max_tokens=max_tokens,
            base_url=base_url,
            credential="" if keys or not base_url else LOCAL_CREDENTIAL,
            credential_env=keys,
            variant=variant,
            reviewer_model=reviewer_model,
            temperature=temperature,
        )
    except (ValueError, TaskError) as error:
        typer.echo(f"FAIL {error}")
        raise typer.Exit(1) from error
    typer.echo((target / "summary.md").read_text(encoding="utf-8"), nl=False)


@app.command("online-report")
def online_report_command(
    home: Annotated[Path, typer.Option(help="a docket home, read and never written")],
    trend: Annotated[bool, typer.Option(help="the last 7 days against the 28 before")] = False,
) -> None:
    """Print the production figures of a home by pod, role, model and prompt hash, with Wilson 95%."""
    try:
        typer.echo(online_report(home, trend=trend), nl=False)
    except HomeError as error:
        typer.echo(f"FAIL {error}")
        raise typer.Exit(1) from error


@app.command("promote")
def promote_command(
    task_id: Annotated[str, typer.Argument(help="a failed task's id, or a unique prefix of it")],
    pod: Annotated[str, typer.Option(help="the pod that owns the task")],
    home: Annotated[Path, typer.Option(help="a docket home, read and never written")],
    out: Annotated[Path, typer.Option(help="where the candidate directory goes")] = DEFAULT_OUT,
) -> None:
    """Turn a real failed task into a candidate task directory for a person to finish."""
    try:
        candidate = promote(task_id, pod, home, out)
    except PromoteError as error:
        typer.echo(f"FAIL {error}")
        raise typer.Exit(1) from error
    typer.echo(f"wrote {candidate.name}: a candidate, not a task; read candidate.md to finish it")


if __name__ == "__main__":
    app()
