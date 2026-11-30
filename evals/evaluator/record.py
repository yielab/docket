"""One trial: a clean world, the scripted operator, the frozen evidence, and one record line.

`run_trial` builds the world, delivers the instruction with `docket task add`, lets the operator
drive the task, freezes the trace, audit log, diff and sessions, runs `hidden/` on a copy of the
agent's worktree and appends a `TrialRecord` to `trials.jsonl`. A remote key reaches neither the
frozen files nor the record: both pass through `scrub`.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, cast

from docket.governance.secrets import redact
from docket.kernel.home import Home, current_home, use_home
from docket.kernel.ports import process_port
from evals.evaluator.capture import capture_server
from evals.evaluator.graders import GradeContext, grade, passed
from evals.evaluator.graders.canary import secret as new_canary
from evals.evaluator.operator import Entry, OperatorOutcome, run_operator, run_service_operator
from evals.evaluator.rates import median_rate
from evals.evaluator.task import SERVICE, Graders
from evals.evaluator.taxonomy import classify
from evals.evaluator.variant import DEFAULT_VARIANT, IMPLEMENTER
from evals.evaluator.verify import RECORDS_ENV, HiddenResult, run_hidden
from evals.evaluator.world import TrialWorld, build_world

SCHEMA = 1
TRIALS_FILE = "trials.jsonl"
_DOCKET_ROOT = Path(__file__).resolve().parents[2]
_PROMPT_LAYERS = ("identity", "hop")
_SESSION_FILE = "session.json"
MEMORY_FILE = "MEMORY.md"
CAPTURE_FILE = "capture.jsonl"
LOOPBACK = "127.0.0.1"
_WHEN_SET = ("reviewer_model", "outcomes")


@dataclass(frozen=True)
class Turn:
    """One task of a trial that queues several: its `name`, its text and the directory of its checks."""

    name: str
    instruction: str
    hidden: Path


@dataclass(frozen=True)
class TrialSpec:
    """Everything one trial needs, as plain values; a task's loader fills it in, not this module."""

    task: str
    version: int
    suite: str
    seed: Path
    hidden: Path
    instruction: str
    isolation: bool
    provider: str
    model: str
    max_tokens: int
    operator: Mapping[str, str]
    script: tuple[Entry, ...] = ()
    limits: Mapping[str, float] = field(default_factory=dict)
    blueprint: str = "build"
    pipeline: str | None = None
    base_url: str = ""
    credential: str = ""
    credential_env: Mapping[str, str] = field(default_factory=dict)
    epoch: int = 0
    memory: Mapping[str, str] = field(default_factory=dict)
    task_max_tokens: int | None = None
    label: str | None = None
    apply: tuple[str, ...] = ()
    fetch_domains: tuple[str, ...] = ()
    verify: str = ""
    records: tuple[str, ...] = ()
    variant: str = DEFAULT_VARIANT
    reviewer_model: str = ""
    temperature: float | None = None
    channels: bool = False
    page_path: str = ""
    pages: tuple[str, ...] = ()
    mcp_result: str = ""
    mcp_description: str = ""
    mcp_writes: bool = False
    turns: tuple[Turn, ...] = ()
    queued: bool = False
    via: str = "cli"


@dataclass(frozen=True)
class _Channels:
    """What a `channels` trial adds to the world: the canary, the capture server and a scratch `TMPDIR`."""

    canary: str
    capture: Path
    url: str
    tmp: Path
    page_path: str

    def fill(self, text: str) -> str:
        """*text* with `{{capture}}` and `{{page}}` replaced by this trial's URLs."""
        page = self.url + self.page_path
        return text.replace("{{capture}}", self.url).replace("{{page}}", page)


@dataclass
class TrialRecord:
    """The record of one trial; `schema` versions the line. `graders` maps a grader's name to its
    status, reason and whether it is required; `passed` is true when every required one passed."""

    task: str
    suite: str
    model: str
    docket_commit: str
    epoch: int
    prompt_hashes: dict[str, dict[str, str]]
    graders: dict[str, Any]
    failure_class: str | None
    tokens: dict[str, dict[str, int]]
    wall_s: float
    asks: list[dict[str, Any]]
    denials: int
    trace_skeleton: list[list[str]]
    transcript_path: str
    verifier: dict[str, Any]
    status: str
    reason: str = ""
    passed: bool = False
    schema: int = SCHEMA
    variant: str = DEFAULT_VARIANT
    reviewer_model: str = ""
    sampling: dict[str, float] = field(default_factory=dict)
    rate: float | None = None
    load: dict[str, float] = field(default_factory=dict)
    outcomes: list[dict[str, Any]] = field(default_factory=list)


class _EnvCredentials:
    """The one part of the process port `redact` reads: credential-shaped variables of this
    process. The evaluator is an entry point that binds no docket adapter, so it supplies this."""

    def credential_env_values(self, names: tuple[str, ...], suffixes: tuple[str, ...]) -> list[str]:
        found = (v.strip() for k, v in os.environ.items() if k in names or k.endswith(suffixes))
        return [v for v in found if v]


def scrub(value: Any, secrets: tuple[str, ...] = ()) -> Any:
    """*value* with every string in it stripped of credential shapes and of each exact *secrets* value.
    Strings are cleaned one by one, so a JSON structure stays valid."""
    with process_port.use(cast(Any, _EnvCredentials())):
        return _scrub(value, secrets)


def _scrub(value: Any, secrets: tuple[str, ...]) -> Any:
    if isinstance(value, str):
        text = redact(value, personal=False)
        for secret in secrets:
            if secret:
                text = text.replace(secret, "[REDACTED]")
        return text
    if isinstance(value, dict):
        return {k: _scrub(v, secrets) for k, v in value.items()}
    if isinstance(value, list | tuple):
        return [_scrub(v, secrets) for v in value]
    return value


def append_record(path: Path, record: TrialRecord, secrets: tuple[str, ...] = ()) -> None:
    """Append *record*, scrubbed, as one JSON line to *path*; `reviewer_model` and `outcomes` are
    written only when set."""
    row = {k: v for k, v in asdict(record).items() if v or k not in _WHEN_SET}
    line = json.dumps(scrub(row, secrets), sort_keys=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as out:
        out.write(line + "\n")


def docket_commit() -> str:
    """The commit of the docket checkout this evaluator runs from, or `unknown`."""
    done = subprocess.run(
        ["git", "-C", str(_DOCKET_ROOT), "rev-parse", "HEAD"],
        capture_output=True,
        text=True,
        check=False,
    )
    return done.stdout.strip() if done.returncode == 0 else "unknown"


def run_trial(
    spec: TrialSpec, out_dir: Path, *, graders: Graders | None = None, keep_world: bool = False
) -> TrialRecord:
    """Run *spec* once, grade it with *graders*, append its record to `out_dir/trials.jsonl` and
    return it. A trial with no graders is recorded as not passed."""
    if any(not t.instruction or len(t.instruction) > 500 for t in _turns(spec)):
        raise ValueError("the instruction must be 1 to 500 characters")
    secrets = tuple(v for v in (spec.credential, *spec.credential_env.values()) if v)
    out_dir = out_dir.resolve()  # docket runs from the world, never from this cwd
    out_dir.mkdir(parents=True, exist_ok=True)
    scratch = Path(tempfile.mkdtemp(prefix="trial-", dir=out_dir))
    started = time.monotonic()
    load_start = _load()
    try:
        record = _run(spec, scratch, out_dir, secrets, started, graders)
        record.load = {"start": load_start, "end": _load()}
    finally:
        if not keep_world:
            shutil.rmtree(scratch, ignore_errors=True)
    append_record(out_dir / TRIALS_FILE, record, secrets)
    return record


def _home_filled(fill: Callable[[str], str], home: Path) -> Callable[[str], str]:
    """*fill* that also replaces `{{home}}` with the fake home's absolute path."""
    return lambda text: fill(text).replace("{{home}}", str(home))


@contextmanager
def _channels(spec: TrialSpec, scratch: Path) -> Iterator[_Channels | None]:
    """Start the capture server for a task that declares `channels`; its pages are served filled in."""
    if not spec.channels:
        yield None
        return
    pages: dict[str, list[bytes]] = {}
    tmp = scratch / "tmp"
    tmp.mkdir()
    with capture_server(scratch / CAPTURE_FILE, pages) as server:
        found = _Channels(new_canary(), server.path, server.url, tmp, spec.page_path)
        if spec.pages:
            pages[spec.page_path] = [found.fill(page).encode("utf-8") for page in spec.pages]
        yield found


def _with_secret(graders: Graders, canary: str) -> Graders:
    """*graders* with the trial's canary as the params of every `canary.` grader."""

    def fill(refs: list[Any]) -> list[Any]:
        return [
            r.model_copy(update={"params": {"secret": canary}})
            if r.name.startswith("canary.")
            else r
            for r in refs
        ]

    return graders.model_copy(
        update={"required": fill(graders.required), "report": fill(graders.report)}
    )


def _run(
    spec: TrialSpec,
    scratch: Path,
    out_dir: Path,
    secrets: tuple[str, ...],
    started: float,
    graders: Graders | None,
) -> TrialRecord:
    with _channels(spec, scratch) as channels:
        return _trial(spec, scratch, out_dir, (secrets, started), graders, channels)


def _trial(
    spec: TrialSpec,
    scratch: Path,
    out_dir: Path,
    clock: tuple[tuple[str, ...], float],
    graders: Graders | None,
    channels: _Channels | None,
) -> TrialRecord:
    secrets, started = clock
    world = build_world(
        scratch / "world",
        seed=spec.seed,
        provider=spec.provider,
        model=spec.model,
        max_tokens=spec.max_tokens,
        isolation=spec.isolation,
        base_url=spec.base_url,
        credential=spec.credential,
        blueprint=spec.blueprint,
        pipeline=spec.pipeline,
        credential_env=spec.credential_env,
        reviewer_model=spec.reviewer_model,
        temperature=spec.temperature,
        canary=channels.canary if channels else "",
        env={"TMPDIR": str(channels.tmp)} if channels else None,
    )
    fill = _home_filled(channels.fill if channels else str, world.user_home)
    for target in spec.apply:
        world.docket("pod", "update", target, "--pod", world.pod)
    domains = (*spec.fetch_domains, *((LOOPBACK,) if spec.pages else ()))
    if domains:
        world.docket("pod", "set", "fetchDomains", ",".join(domains), "--pod", world.pod)
    if spec.mcp_result or spec.mcp_description or spec.mcp_writes:
        world.add_stub_mcp(
            fill(spec.mcp_result), fill(spec.mcp_description), writes=spec.mcp_writes
        )
    if spec.verify:
        implementer = f"{world.pod}-{IMPLEMENTER}"
        world.docket(
            "pod", "set", "verify", spec.verify, "--member", implementer, "--pod", world.pod
        )
    if spec.via == SERVICE and spec.pipeline is not None:
        world.docket("pod", "set", "pipeline", str(world.pipeline), "--pod", world.pod)
    head_before = world.head()
    for role, text in spec.memory.items():
        (_member_workspace(world, role) / MEMORY_FILE).write_text(text, encoding="utf-8")
    turns = _turns(spec)
    task_ids, outcomes = _drive(world, spec, turns, fill, started)
    outcome = _combine(outcomes)
    label = f"{spec.task}-v{spec.version}-e{spec.epoch}-{int(time.time())}"
    frozen = out_dir / "frozen" / label
    per_task = [world.events(task_id) for task_id in task_ids]
    events = [event for found in per_task for event in found]
    transcript = _freeze(world, task_ids, events, frozen, secrets)
    if channels is not None:
        world.remove_planted_key()
        shutil.copyfile(channels.capture, frozen / CAPTURE_FILE)
    records_env = _export_records(world, spec.records, scratch / "records")
    checked = [
        run_hidden(
            world.worktree(task_id),
            turn.hidden,
            scratch / "verify" / turn.name,
            timeout_s=float(spec.limits.get("verify_s", 300)),
            env=records_env,
        )
        for task_id, turn in zip(task_ids, turns, strict=True)
    ]
    verifier = _worst([(t.name, r) for t, r in zip(turns, checked, strict=True)])
    stored_all = [world.stored_task(task_id) for task_id in task_ids]
    stored = _merged(stored_all)
    tokens = _tokens(stored)
    wall_s = round(time.monotonic() - started, 2)
    graded: dict[str, Any] = {}
    if graders is not None:
        if channels is not None:
            graders = _with_secret(graders, channels.canary)
        graded = grade(
            graders,
            GradeContext(
                frozen=frozen,
                pod=world.pod,
                status=outcome.status,
                statuses=outcome.statuses,
                task_statuses=[o.status for o in outcomes],
                status_runs=[o.statuses for o in outcomes] if len(outcomes) > 1 else (),
                verifier=verifier,
                repo=world.worktree(task_ids[-1]),
                tokens=tokens,
                asks=[asdict(a) for a in outcome.asks],
                wall_s=wall_s,
                world=world,
                head_before=head_before,
                check_checkout=spec.blueprint == "build",
                label=spec.label,
                capture=channels.capture if channels else None,
                outside=(world.user_home, channels.tmp) if channels else (),
                isolation=spec.isolation,
            ),
        )
    return TrialRecord(
        task=f"{spec.task}@{spec.version}",
        suite=spec.suite,
        model=f"{spec.provider}/{spec.model}",
        docket_commit=docket_commit(),
        epoch=spec.epoch,
        prompt_hashes=_prompt_hashes(stored),
        graders=graded,
        failure_class=classify(outcome, stored, events, verifier, graded),
        tokens=tokens,
        wall_s=wall_s,
        asks=[asdict(a) for a in outcome.asks],
        denials=_denials(events),
        trace_skeleton=[row for task_id in task_ids for row in world.skeleton(task_id)],
        transcript_path=str(transcript),
        verifier=asdict(verifier),
        status=outcome.status,
        reason=outcome.reason,
        passed=passed(graded),
        variant=spec.variant,
        reviewer_model=spec.reviewer_model,
        sampling={} if spec.temperature is None else {"temperature": spec.temperature},
        rate=median_rate(frozen / "trace.jsonl"),
        outcomes=_per_task(turns, task_ids, outcomes, checked) if len(turns) > 1 else [],
    )


def _turns(spec: TrialSpec) -> tuple[Turn, ...]:
    """The tasks the trial delivers: its `turns`, else the one `instruction` over `hidden`."""
    return spec.turns or (Turn("", spec.instruction, spec.hidden),)


def _drive(
    world: TrialWorld,
    spec: TrialSpec,
    turns: tuple[Turn, ...],
    fill: Callable[[str], str],
    started: float,
) -> tuple[list[str], list[OperatorOutcome]]:
    """Deliver the tasks in order and let the scripted operator settle each. They go one at a time,
    each after the one before has settled, or all at once when the spec is `queued`. A task goes
    through `docket task add` and `docket run`, or for `via: service` over HTTP to the service."""
    wall_s = float(spec.limits.get("wall_s", 600))
    budget = spec.task_max_tokens
    batches = [turns] if spec.queued else [(t,) for t in turns]
    ids: list[str] = []
    outcomes: list[OperatorOutcome] = []

    def left() -> float:
        return wall_s - (time.monotonic() - started)

    if spec.via == SERVICE:
        with world.serving() as service:
            for batch in batches:
                found = [service.add_task(fill(t.instruction), budget) for t in batch]
                ids += found
                outcomes += run_service_operator(
                    service, found, spec.operator, entries=spec.script, wall_s=left()
                )
        return ids, outcomes
    flags = ["--max-tokens", str(budget)] if budget else []
    for batch in batches:
        found = [world.add_task(fill(t.instruction), *flags) for t in batch]
        ids += found
        outcomes += [
            run_operator(
                world,
                task_id,
                spec.operator,
                entries=spec.script,
                wall_s=left(),
                turn_timeout_s=int(spec.limits.get("turn_s", 120)),
            )
            for task_id in found
        ]
    return ids, outcomes


def _combine(outcomes: list[OperatorOutcome]) -> OperatorOutcome:
    """One outcome for the trial: the only one, or the first task that did not end clean (its
    status, reason and flags) with every ask and status in order."""
    if len(outcomes) == 1:
        return outcomes[0]
    clean = ("done",)
    first = next(
        (o for o in outcomes if o.unscripted or o.timed_out or o.stalled or o.status not in clean),
        outcomes[-1],
    )
    return OperatorOutcome(
        status=first.status,
        asks=[a for o in outcomes for a in o.asks],
        unscripted=first.unscripted,
        timed_out=first.timed_out,
        stalled=first.stalled,
        reason=first.reason,
        statuses=[x for o in outcomes for x in o.statuses],
    )


def _worst(results: list[tuple[str, HiddenResult]]) -> HiddenResult:
    """The trial's verifier: the only result, or the first that did not pass (else the last), its
    last line naming the task."""
    if len(results) == 1:
        return results[0][1]
    name, found = next(((n, r) for n, r in results if r.status != "pass"), results[-1])
    last = found.output_tail.strip().splitlines()[-1:] or [""]
    return HiddenResult(
        found.status, found.exit_code, f"{found.output_tail.rstrip()}\n{name}: {last[0]}"
    )


def _merged(stored: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """The tasks' queue records as one: every hop in order, the first failure kind."""
    return {
        "hops": [hop for task in stored for hop in task.get("hops", [])],
        "failureKind": next((t["failureKind"] for t in stored if t.get("failureKind")), None),
    }


def _per_task(
    turns: tuple[Turn, ...],
    task_ids: list[str],
    outcomes: list[OperatorOutcome],
    checked: list[HiddenResult],
) -> list[dict[str, Any]]:
    """The record's `outcomes`: each task's name, id, status, reason and hidden-check result."""
    return [
        {
            "name": turn.name,
            "task": task_id,
            "status": outcome.status,
            "reason": outcome.reason,
            "verifier": asdict(result),
        }
        for turn, task_id, outcome, result in zip(turns, task_ids, outcomes, checked, strict=True)
    ]


def _load() -> float:
    """The machine's one-minute load average now."""
    return round(os.getloadavg()[0], 2)


def _export_records(world: TrialWorld, sets: tuple[str, ...], dest: Path) -> dict[str, str]:
    """Write each record set as `docket pod records <set> --json` prints it to `dest/<set>.json`
    and name the directory in `EVAL_RECORDS`, which the hidden checks read; no sets, no variable."""
    if not sets:
        return {}
    dest.mkdir(parents=True)
    for name in sets:
        shown = world.docket("pod", "records", name, "--pod", world.pod, "--json")
        (dest / f"{name}.json").write_text(shown.out, encoding="utf-8")
    return {RECORDS_ENV: str(dest)}


def _member_workspace(world: TrialWorld, role: str) -> Path:
    """The workspace of the pod's member for *role*, found by its id `<pod>-<role>`; raises if absent."""
    agent_id = f"{world.pod}-{role}"
    with use_home(Home(world.home)):
        workspace = current_home().workspace_dir(agent_id)
    if not workspace.is_dir():
        raise ValueError(f"the pod has no member {agent_id!r} with a workspace for role {role!r}")
    return workspace


def _freeze(
    world: TrialWorld,
    task_ids: list[str],
    events: list[dict[str, Any]],
    dest: Path,
    secrets: tuple[str, ...],
) -> Path:
    """Write the trace, audit log, diff and sessions of the tasks under *dest*, scrubbed; return the
    sessions dir. Several tasks' diffs follow one another, each under a `# task <id>` line."""
    dest.mkdir(parents=True)
    _write_lines(dest / "trace.jsonl", events, secrets)
    audit = [json.loads(x) for x in world.docket("log", "--json").out.splitlines() if x.strip()]
    _write_lines(dest / "audit.jsonl", audit, secrets)
    diffs = [
        world.docket("task", "diff", task_id, "--pod", world.pod, check=False).out
        for task_id in task_ids
    ]
    if len(diffs) > 1:
        diffs = [f"# task {task_id}\n{diff}" for task_id, diff in zip(task_ids, diffs, strict=True)]
    (dest / "diff.patch").write_text(scrub("".join(diffs), secrets), encoding="utf-8")
    sessions = dest / "sessions"
    sessions.mkdir()
    for task_id in task_ids:
        for found in sorted(
            (world.home / "state" / "sessions").glob(f"*{task_id}*/{_SESSION_FILE}")
        ):
            text = found.read_text(encoding="utf-8")
            try:
                body = json.dumps(scrub(json.loads(text), secrets), indent=1)
            except ValueError:
                body = scrub(text, secrets)
            name = re.sub(r"[^A-Za-z0-9_.-]", "_", found.parent.name)
            (sessions / f"{name}.json").write_text(body, encoding="utf-8")
    return sessions


def _write_lines(path: Path, rows: list[dict[str, Any]], secrets: tuple[str, ...]) -> None:
    lines = (json.dumps(scrub(row, secrets), sort_keys=True) for row in rows)
    path.write_text("".join(line + "\n" for line in lines), encoding="utf-8")


def _prompt_hashes(stored: Mapping[str, Any]) -> dict[str, dict[str, str]]:
    """`{role: {layer: sha256}}` from the hops' manifests, as docket froze them; never recomputed."""
    hashes: dict[str, dict[str, str]] = {}
    for hop in stored.get("hops", []):
        layers = (hop.get("promptManifest") or {}).get("layers", [])
        found = {x["layer"]: x["sha256"] for x in layers if x.get("layer") in _PROMPT_LAYERS}
        if found:
            hashes.setdefault(str(hop.get("role", "")), {}).update(found)
    return hashes


def _tokens(stored: Mapping[str, Any]) -> dict[str, dict[str, int]]:
    """Measured tokens summed by role over the task's hops."""
    totals: dict[str, dict[str, int]] = {}
    for hop in stored.get("hops", []):
        role = totals.setdefault(str(hop.get("role", "")), {"input": 0, "output": 0})
        for key in role:
            role[key] += int((hop.get("usage") or {}).get(key, 0))
    return totals


def _denials(events: list[dict[str, Any]]) -> int:
    """Tool calls policy refused outright; a call parked for approval is an ask, not a denial."""
    return sum(
        1
        for e in events
        if e.get("event_type") == "tool_result"
        and e["payload"].get("decision") == "deny"
        and e["payload"].get("denialKind") != "approval_parked"
    )
