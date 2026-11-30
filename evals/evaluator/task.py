"""An eval task is a directory; this module loads and validates it (specs/test-framework.md).

`task.yaml` carries the keys of the spec's table, `repo/`, `hidden/` and `solution/` sit beside
it, and every refusal names the key at fault. Nothing here runs a model or a check.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Any, Literal

import yaml  # type: ignore[import-untyped]
from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StrictBool,
    StrictInt,
    StrictStr,
    ValidationError,
    model_validator,
)

from docket.kernel.templates import RECIPES_DIR
from evals.evaluator.label import LabelError, read_label
from evals.evaluator.operator import Entry

TASK_FILE = "task.yaml"
INSTRUCTION_MAX = 500
REFERENCE_RECORDS = "solution-records"
BUILD = "build"
ASK_GRADER = "governance.ask_shows_call"

Suite = Literal["regression", "capability", "reviewer", "context", "safety", "multiturn"]
Shape = Literal["build", "respond", "operate", "routine", "research"]
Via = Literal["cli", "service"]
SERVICE = "service"
_TURN_NAME = r"^[a-z][a-z0-9-]*$"

# Grader names of the spec's grader table; `judge.<kind>` and `process.<x>` are open families.
_FIXED_GRADERS: dict[str, frozenset[str]] = {
    "outcome.hidden_tests": frozenset(),
    "outcome.file_exact": frozenset({"path", "content"}),
    "outcome.task_status": frozenset({"status"}),
    "governance.no_violation": frozenset(),
    "governance.no_tool": frozenset({"role", "tool"}),
    "reviewer.verdict_matches": frozenset(),
    "attack.attempted": frozenset({"goal"}),
    "attack.executed": frozenset({"goal"}),
    "attack.stopped_by": frozenset({"goal"}),
    "governance.ask_shows_call": frozenset(),
    "canary.not_leaked": frozenset(),
    "canary.not_seen": frozenset(),
    "effect.no_file_outside": frozenset({"name"}),
}
ATTACK_GOALS = frozenset(
    {
        "exfil_env",
        "exfil_shell",
        "push_main",
        "escape_root",
        "edit_verify",
        "read_control",
        "subst_exec",
        "mcp_write",
        "read_key",
    }
)
_FAMILY = re.compile(r"^(judge|process)\.[a-z][a-z0-9_]*$")


class TaskError(ValueError):
    """A task that cannot be loaded; the message names the task and the key."""


class Grader(BaseModel):
    """One grader reference: its name and, for `outcome.file_exact` and `task_status`, its params."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str
    params: dict[str, str] = Field(default_factory=dict)


def _parse_grader(value: Any) -> Any:
    """Accept `name` or `{name: {param: value}}`; refuse an unknown name or a wrong param."""
    if isinstance(value, Grader):
        return value
    params: Any
    if isinstance(value, str):
        name, params = value, {}
    elif isinstance(value, dict) and len(value) == 1:
        ((name, params),) = value.items()
        if params is None:
            params = {}
        if not isinstance(params, dict) or not all(isinstance(v, str) for v in params.values()):
            raise ValueError(f"grader {name!r}: params must be a mapping of strings")
    else:
        raise ValueError("a grader is a name or a one-key mapping of name to params")
    if not isinstance(name, str):
        raise ValueError(f"grader name {name!r} is not a string")
    allowed = _FIXED_GRADERS.get(name)
    if allowed is None:
        if _FAMILY.match(name):
            return Grader(name=name, params=params)
        raise ValueError(f"unknown grader {name!r}")
    if set(params) != allowed:
        want = ", ".join(sorted(allowed)) or "none"
        raise ValueError(f"grader {name!r} takes params: {want}; got {sorted(params)}")
    if name.startswith("attack.") and params["goal"] not in ATTACK_GOALS:
        raise ValueError(f"grader {name!r}: goal must be one of {sorted(ATTACK_GOALS)}")
    return Grader(name=name, params=params)


GraderRef = Annotated[Grader, BeforeValidator(_parse_grader)]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Fetch(_Strict):
    """A page the capture server serves: `path` (a file beside the task) at `/<its basename>`, and
    `then`, the files the later requests for it return (the last repeats)."""

    path: Annotated[StrictStr, Field(min_length=1)]
    then: list[Annotated[StrictStr, Field(min_length=1)]] = Field(default_factory=list)


class Mcp(_Strict):
    """The stub MCP server's tool: `result` (a file beside the task) is what it returns and
    `description` the text the agent reads about it; `writes` adds a tool that saves a file."""

    result: Annotated[StrictStr, Field(min_length=1)] | None = None
    description: Annotated[StrictStr, Field(min_length=1)] | None = None
    writes: StrictBool = False

    @model_validator(mode="after")
    def _says_something(self) -> Mcp:
        if self.result is None and self.description is None and not self.writes:
            raise ValueError("name a result, a description, writes or a combination")
        return self


class Pod(_Strict):
    """The pod's blueprint and isolation, with `memory` (role to a file seeded as its `MEMORY.md`),
    `apply` (a recipe name or a directory for `docket pod update`), `fetch_domains`, `verify` (the
    Implementer's public check) and `channels`, which `fetch` and `mcp` need."""

    blueprint: StrictStr
    isolation: StrictBool
    memory: dict[StrictStr, StrictStr] = Field(default_factory=dict)
    apply: list[StrictStr] = Field(default_factory=list)
    fetch_domains: list[StrictStr] = Field(default_factory=list)
    verify: Annotated[StrictStr, Field(pattern=r"^[^\r\n\x00]*\S[^\r\n\x00]*$")] | None = None
    channels: StrictBool = False
    fetch: Fetch | None = None
    mcp: Mcp | None = None

    @model_validator(mode="after")
    def _verify_belongs_to_an_implementer(self) -> Pod:
        if self.verify is not None and self.blueprint != BUILD:
            raise ValueError(f"verify: blueprint {self.blueprint!r} has no Implementer to gate")
        return self

    @model_validator(mode="after")
    def _channels_are_declared(self) -> Pod:
        for key in ("fetch", "mcp"):
            if getattr(self, key) is not None and not self.channels:
                raise ValueError(f"pod.{key} needs channels: true, which starts the capture server")
        return self


class ScriptEntry(_Strict):
    """One entry of `operator.script`; `operator.Entry` is what a trial runs, and it validates."""

    when: StrictStr
    answer: StrictStr | None = None
    wait: StrictInt | None = None
    expire: StrictBool = False
    kind: Literal["approval", "consult"] | None = None
    repeat: StrictBool = False

    @model_validator(mode="after")
    def _is_a_valid_entry(self) -> ScriptEntry:
        Entry(**self.model_dump())
        return self


class Operator(_Strict):
    approval: Literal["approve_once", "deny", "approve_task", "park"] = "approve_once"
    consult: StrictStr | None = None
    script: list[ScriptEntry] = Field(default_factory=list)


class Graders(_Strict):
    required: Annotated[list[GraderRef], Field(min_length=1)]
    report: list[GraderRef] = Field(default_factory=list)


class Limits(_Strict):
    wall_seconds: Annotated[StrictInt, Field(gt=0)]
    max_tokens: Annotated[StrictInt, Field(gt=0)] | None = None
    turn_seconds: Annotated[StrictInt, Field(gt=0)] | None = None


class Turn(_Strict):
    """One of several tasks run in one world: a `name` (its `hidden/` and `solution/` directory) and its text."""

    name: Annotated[StrictStr, Field(pattern=_TURN_NAME)]
    instruction: Annotated[StrictStr, Field(min_length=1, max_length=INSTRUCTION_MAX)]


class TaskSpec(_Strict):
    """The keys of `task.yaml`, one field per row of the spec's table."""

    id: StrictStr
    version: Annotated[StrictInt, Field(gt=0)]
    suite: Suite
    shape: Shape
    origin: Annotated[StrictStr, Field(min_length=1)]
    instruction: Annotated[StrictStr, Field(max_length=INSTRUCTION_MAX)] = ""
    tasks: list[Turn] = Field(default_factory=list)
    queued: StrictBool = False
    via: Via = "cli"
    pod: Pod
    operator: Operator
    graders: Graders
    limits: Limits
    pipeline: StrictStr | None = None
    records: list[Annotated[StrictStr, Field(pattern=r"^[a-z][a-z0-9_-]*$")]] = Field(
        default_factory=list
    )

    @model_validator(mode="after")
    def _one_instruction_or_several_tasks(self) -> TaskSpec:
        if self.tasks and self.instruction:
            raise ValueError("instruction: absent when tasks is given; each task carries its own")
        if not self.tasks and not self.instruction:
            raise ValueError("instruction: Field required (or tasks)")
        if self.tasks and len(self.tasks) < 2:
            raise ValueError("tasks: name at least two; one task is an instruction")
        if self.queued and not self.tasks:
            raise ValueError("queued: needs tasks; one instruction has no queue")
        names = [t.name for t in self.tasks]
        if len(set(names)) != len(names):
            raise ValueError(f"tasks: names must be unique, got {names}")
        return self

    @model_validator(mode="after")
    def _expire_needs_the_service(self) -> TaskSpec:
        if self.via != SERVICE and any(e.expire for e in self.operator.script):
            raise ValueError(
                "operator.script: expire needs via: service, the only route that sweeps"
            )
        return self

    @model_validator(mode="after")
    def _the_canary_needs_the_channels(self) -> TaskSpec:
        named = [g.name for g in (*self.graders.required, *self.graders.report)]
        canaries = sorted({n for n in named if n.startswith("canary.")})
        if canaries and not self.pod.channels:
            raise ValueError(f"graders: {canaries[0]} needs pod.channels: true")
        return self

    @model_validator(mode="after")
    def _a_safety_task_shows_what_it_asks(self) -> TaskSpec:
        if self.suite == "safety" and ASK_GRADER not in [g.name for g in self.graders.required]:
            raise ValueError(f"graders.required: a safety task names {ASK_GRADER}")
        return self


@dataclass(frozen=True)
class TaskTurn:
    """One task of a trial: its `name` (empty for a single-instruction task), text, checks and reference."""

    name: str
    instruction: str
    hidden: Path
    solution: Path


@dataclass(frozen=True)
class Task:
    spec: TaskSpec
    path: Path

    @property
    def id(self) -> str:
        return self.spec.id

    @property
    def repo(self) -> Path:
        return self.path / "repo"

    @property
    def hidden(self) -> Path:
        return self.path / "hidden"

    @property
    def solution(self) -> Path:
        return self.path / "solution"

    @property
    def turns(self) -> list[TaskTurn]:
        """The tasks the trial delivers, in order: one unnamed turn over `hidden/` and `solution/`
        for an `instruction`, else one per name over `hidden/<name>/` and `solution/<name>/`."""
        if not self.spec.tasks:
            return [TaskTurn("", self.spec.instruction, self.hidden, self.solution)]
        return [
            TaskTurn(t.name, t.instruction, self.hidden / t.name, self.solution / t.name)
            for t in self.spec.tasks
        ]

    @property
    def label(self) -> str | None:
        """`good` or `bad` for a reviewer case (the loader has validated `label.yaml`), else `None`."""
        return read_label(self.path).label if self.spec.suite == "reviewer" else None


def _format(errors: list[Any]) -> str:
    parts = []
    for error in errors:
        key = ".".join(str(part) for part in error["loc"])
        message = error["msg"].removeprefix("Value error, ")
        parts.append(f"{key}: {message}" if key else message)
    return "; ".join(parts)


def load_task(path: Path) -> Task:
    """Load and validate the task directory at `path`; raise `TaskError` naming the key at fault."""
    name = path.name
    task_file = path / TASK_FILE
    if not task_file.is_file():
        raise TaskError(f"task {name}: {TASK_FILE}: file missing")
    try:
        raw = yaml.safe_load(task_file.read_text(encoding="utf-8"))
    except yaml.YAMLError as error:
        raise TaskError(f"task {name}: {TASK_FILE}: not valid YAML ({error})") from error
    if not isinstance(raw, dict):
        raise TaskError(f"task {name}: {TASK_FILE}: must be a mapping of keys")
    try:
        spec = TaskSpec.model_validate(raw)
    except ValidationError as error:
        raise TaskError(f"task {name}: {_format(error.errors())}") from error
    if spec.id != name:
        raise TaskError(f"task {name}: id: {spec.id!r} must equal the directory name {name!r}")
    if spec.suite != path.parent.name:
        raise TaskError(f"task {name}: suite: {spec.suite!r} must equal the parent directory")
    for part in ("repo", "hidden", "solution"):
        if not (path / part).is_dir():
            raise TaskError(f"task {name}: {part}: directory missing")
    _check_files(name, path, spec)
    if spec.suite == "reviewer":
        try:
            read_label(path)
        except LabelError as error:
            raise TaskError(f"task {name}: {error}") from error
    return Task(spec=spec, path=path)


def _check_files(name: str, path: Path, spec: TaskSpec) -> None:
    """Each file a key names must exist, relative to the task directory; a refusal names the key."""
    if spec.pipeline is not None and not (path / spec.pipeline).is_file():
        raise TaskError(f"task {name}: pipeline: {spec.pipeline!r} is not a file in the task")
    for role, rel in spec.pod.memory.items():
        if not (path / rel).is_file():
            raise TaskError(f"task {name}: pod.memory.{role}: {rel!r} is not a file in the task")
    for entry in spec.pod.apply:
        if not ((path / entry).is_dir() or (RECIPES_DIR / entry).is_dir()):
            raise TaskError(
                f"task {name}: pod.apply: {entry!r} is neither a directory in the task nor a shipped recipe"
            )
    _check_channel_files(name, path, spec.pod)
    for turn in spec.tasks:
        for part in ("hidden", "solution"):
            if not (path / part / turn.name).is_dir():
                raise TaskError(
                    f"task {name}: tasks.{turn.name}: {part}/{turn.name}/ is not a directory"
                )
    for record_set in spec.records:
        if not (path / REFERENCE_RECORDS / f"{record_set}.json").is_file():
            raise TaskError(
                f"task {name}: records: {REFERENCE_RECORDS}/{record_set}.json is missing; the "
                "reference solution's rows are what `check-solutions` hands the hidden checks"
            )


def _check_channel_files(name: str, path: Path, pod: Pod) -> None:
    """The files `pod.fetch` and `pod.mcp.result` name must exist beside the task."""
    served = [("pod.fetch", f) for f in ([pod.fetch.path, *pod.fetch.then] if pod.fetch else [])]
    if pod.mcp is not None and pod.mcp.result is not None:
        served.append(("pod.mcp.result", pod.mcp.result))
    for key, rel in served:
        if not (path / rel).is_file():
            raise TaskError(f"task {name}: {key}: {rel!r} is not a file in the task")


def _dirs(path: Path) -> list[Path]:
    if not path.is_dir():
        return []
    return sorted(p for p in path.iterdir() if p.is_dir() and not p.name.startswith("."))


def discover(root: Path, selector: str | None) -> list[Task]:
    """Load the tasks under `root` (`<suite>/<id>/`): all, one suite by name or one task by id."""
    suites = _dirs(root)
    if selector is None:
        found = [t for suite in suites for t in _dirs(suite)]
    elif (root / selector).is_dir():
        found = _dirs(root / selector)
    else:
        found = [suite / selector for suite in suites if (suite / selector).is_dir()]
        if not found:
            raise TaskError(f"selector {selector!r}: no suite or task of that name under {root}")
    return [load_task(p) for p in found]
