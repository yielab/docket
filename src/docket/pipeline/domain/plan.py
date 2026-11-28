"""The pipeline executor and generalized gate resolution.

``pipeline/domain/spec.py`` defines the pipeline *format*; a role's ``gateContract`` is
descriptive data the caller passes in as a :class:`RoleRegistry`. This module makes both load-bearing: it
resolves a :class:`~docket.pipeline.domain.spec.PipelineSpec` against a pod's live roster
into a concrete, deterministic :class:`ExecutionPlan`, and gate execution reads a
step's *resolved* gate -- its own, or (only when omitted) its archetype's
``gateContract`` -- instead of branching on a hardcoded role name.

Deliberately **pure and dispatch-independent**: no filesystem I/O, no subprocess, no
import of ``hops/application/executor.py`` (the dependency runs one-way -- the executor's hop
loop calls back into :func:`resolve_plan`/:func:`resolve_gate`/:func:`parse_verdict`/
:func:`run_group`; the reverse would be a cycle). ``docket pod plan`` renders
directly from :func:`resolve_plan` too, so there is never a second, drift-prone
pretty-printer.

Determinism contract (test-pinned): :func:`resolve_plan` is a pure function of
``(spec, roster, registry)`` -- always byte-identical, independent of wall-clock
time, dict-iteration order, or which thread calls it. See
specs/functional/pod-dispatch.spec.md's "Generalized gate execution".
"""

from __future__ import annotations

import re
import threading
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextvars import copy_context
from dataclasses import dataclass
from typing import Any, Protocol, TypeVar

from docket.pipeline.domain import gates as _gates
from docket.pipeline.domain import spec as _pipeline
from docket.pipeline.domain import step as _step

# ── Role data the plan reads (supplied by the caller, never imported) ────────


class RoleGateContract(Protocol):
    """A role's descriptive gate: ``kind`` and, for ``verdict``, its ``regexes``."""

    @property
    def kind(self) -> str: ...

    @property
    def regexes(self) -> tuple[str, ...]: ...


class RoleDefinition(Protocol):
    """What a plan reads of a role: its gate contract."""

    @property
    def gate_contract(self) -> RoleGateContract: ...


class RoleRegistry(Protocol):
    """The roles a pod can name, by name -- ``teams.roles.ArchetypeRegistry`` satisfies it."""

    def get(self, name: str) -> RoleDefinition | None: ...


# ── Planning (pure, deterministic) ───────────────────────────────────────────


@dataclass(frozen=True)
class PlannedUnit:
    """One resolved, runnable step target — a role/agent, its gate, and overrides.
    ``member_id`` is the concrete agent id, or ``None`` when the step targets a
    ``role`` the pod doesn't have (``skipped`` is ``True`` then). A step targeting a
    specific ``agent`` id is never skipped by planning -- whether that id actually
    belongs to this pod is an execution-time concern, not a planning one."""

    step_id: str
    role: str | None
    agent: str | None
    archetype: str | None
    member_id: str | None
    gate: _gates.Gate | None
    retries: int | None
    timeout: int | None
    # A copy of the step's own `model` override (see `_pipeline.Step.model`), or `None` --
    # resolved and applied for this hop only by `hops/application/runner.py`'s hop-execution call,
    # never written back to the target's own persisted meta. See
    # specs/functional/pod-dispatch.spec.md ("Per-hop execution").
    model: str | None = None
    # A copy of the step's own `tools` (see `_step.Step`), or `None`; it reaches the hop's turn as
    # the driver's hop coordinate (`hops/application/compose.py`).
    tools: tuple[str, ...] | None = None
    skipped: bool = False
    # A command step's `when` (dumped by alias: "changed"/"var"/"is"/"memberPresent")
    # and `run` -- `None` for an ordinary role/agent step. See
    # specs/functional/pipeline-format.spec.md ("Conditional steps and command steps").
    when: dict[str, Any] | None = None
    run: str | None = None
    # A command step's own extra environment (a copy of ``Step.env``), or ``None``.
    env: dict[str, str] | None = None
    # An operator-input step spec, or `None` for a regular role/agent/run step.
    input: _step.InputSpec | None = None
    # A wait step's duration and probe, or `None` for any other step.
    wait: str | None = None
    until: _step.WaitUntil | None = None
    # The step's own outcome-routing map (a copy of ``Step.on``), or ``None``.
    # See specs/functional/pipeline-format.spec.md ("Outcome routing").
    on: dict[str, Any] | None = None
    # A records-check step's query and message, or `None` for any other step
    # (specs/functional/pipeline-format.spec.md, "Records-check steps").
    check: str | None = None
    check_message: str | None = None

    @property
    def runs_turn(self) -> bool:
        """Whether the step runs an agent turn: it is none of a command, an input, a wait or a
        records-check step."""
        return self.run is None and self.input is None and self.wait is None and self.check is None


@dataclass(frozen=True)
class PlannedGroup:
    """A ``parallel`` step: children run concurrently, joined before advancing."""

    step_id: str
    children: tuple[PlannedUnit, ...]


PlannedNode = PlannedUnit | PlannedGroup


@dataclass(frozen=True)
class ExecutionPlan:
    """The fully resolved, ready-to-run shape of a pipeline against one pod. ``nodes``
    is top-level order (``parallel`` groups as a single node); a role-targeted unit
    the pod doesn't have still appears, marked ``skipped`` -- so ``docket pod
    plan`` can show an operator *why* a step won't run, not silently omit it."""

    pipeline_name: str
    nodes: tuple[PlannedNode, ...]

    def runnable_nodes(self) -> tuple[PlannedNode, ...]:
        """``nodes`` with skipped (role-absent) unit steps filtered out -- the
        executor's actual walk order, since a skipped unit consumes no pipeline
        position."""
        return tuple(n for n in self.nodes if not (isinstance(n, PlannedUnit) and n.skipped))


def _gate_from_contract(gc: RoleGateContract) -> _gates.Gate | None:
    """Translate an archetype's descriptive ``gateContract`` into a real Gate. For
    ``verdict``, the first regex is the passing value and every other one just fails
    the step (no rework -- a step wanting a bounded rework loop must declare its own
    ``VerdictGate`` with an explicit ``rework`` edge; an archetype's gate contract
    carries no rework data). See specs/functional/role-archetypes.spec.md."""
    if gc.kind == "none":
        return None
    if gc.kind == "mechanical":
        return _gates.MechanicalGate(command=None)
    if gc.kind == "approval":
        return _gates.ApprovalGate()
    if gc.kind == "verdict":
        if not gc.regexes:
            return None
        pattern = r"^\s*(" + "|".join(gc.regexes) + r")\b"
        return _gates.VerdictGate(
            pattern=pattern,
            pass_values=[gc.regexes[0]],
            case_sensitive=False,
            rework=None,
        )
    return None  # pragma: no cover - GateContract's own __post_init__ forbids this


def resolve_gate(step: _step.Step, registry: RoleRegistry) -> _gates.Gate | None:
    """The gate a step actually runs under. A step's own declared ``gate`` always
    wins; only when it omits one does this fall back to the resolved archetype's
    ``gateContract``, looked up by ``step.archetype`` if set else ``step.role``
    (every built-in archetype's name equals its pod role name, so a plain
    ``role: implementer`` step resolves the implementer archetype's ``mechanical``
    contract). No resolvable archetype means no gate -- the step always advances."""
    if step.gate is not None:
        return step.gate
    name = step.archetype or step.role
    if not name:
        return None
    arch = registry.get(name)
    if arch is None:
        return None
    return _gate_from_contract(arch.gate_contract)


def _resolve_unit(step: _step.Step, roster: dict[str, str], registry: RoleRegistry) -> PlannedUnit:
    if step.run is not None:
        # A command step needs no member -- it never runs an agent turn.
        member_id: str | None = None
        skipped = False
    elif step.input is not None or step.wait is not None or step.check is not None:
        # An input, wait or records-check step needs no member -- it asks the operator, sleeps,
        # or reads the pod's records.
        member_id = None
        skipped = False
    elif step.agent is not None:
        member_id = step.agent
        skipped = False
    else:
        assert step.role is not None  # PipelineSpec's own validator guarantees this
        member_id = roster.get(step.role)
        skipped = member_id is None
    return PlannedUnit(
        step_id=step.id,
        role=step.role,
        agent=step.agent,
        archetype=step.archetype,
        member_id=member_id,
        gate=resolve_gate(step, registry),
        retries=step.retries,
        timeout=step.timeout,
        model=step.model,
        tools=tuple(step.tools) if step.tools is not None else None,
        skipped=skipped,
        when=step.when.model_dump(exclude_none=True, by_alias=True) if step.when else None,
        run=step.run,
        env=dict(step.env) if step.env else None,
        input=step.input,
        wait=step.wait,
        until=step.until,
        on=step.on,
        check=step.check,
        check_message=step.message,
    )


def resolve_plan(
    spec: _pipeline.PipelineSpec,
    roster: dict[str, str],
    *,
    registry: RoleRegistry,
) -> ExecutionPlan:
    """Resolve *spec* against a pod's ``{role: member_id}`` roster. Pure and
    deterministic (see module docstring). *roster* should already be
    role-order-stable -- this function imposes no order beyond the spec's own
    ``steps`` order, fixed at parse time."""
    nodes: list[PlannedNode] = []
    for step in spec.steps:
        if step.parallel:
            children = tuple(_resolve_unit(c, roster, registry) for c in step.parallel)
            nodes.append(PlannedGroup(step_id=step.id, children=children))
        else:
            nodes.append(_resolve_unit(step, roster, registry))
    return ExecutionPlan(pipeline_name=spec.name, nodes=tuple(nodes))


def render_plan(plan: ExecutionPlan) -> str:
    """The one ``docket pod plan`` renderer: a numbered line per step (``-`` when the pod cannot
    run it) with its id column, what it does and ``gate: <words>``; a parallel group's children
    are indented under its line."""
    mark_width = len(f"{len(plan.runnable_nodes())}.")
    nested = 2
    widths = [len(n.step_id) for n in plan.nodes]
    widths += [
        len(c.step_id) + nested
        for n in plan.nodes
        if isinstance(n, PlannedGroup)
        for c in n.children
    ]
    width = max(widths, default=0)
    lines = [f"Pipeline: {plan.pipeline_name}"]
    position = 0
    for node in plan.nodes:
        if isinstance(node, PlannedGroup):
            position += 1
            lines.append(_row(f"{position}.", node.step_id, "in parallel", mark_width, width))
            for child in node.children:
                lines.append(
                    _row(
                        "",
                        " " * nested + child.step_id,
                        _render_unit(child),
                        mark_width,
                        width,
                    )
                )
            continue
        if node.skipped:
            mark = "-"
        else:
            position += 1
            mark = f"{position}."
        lines.append(_row(mark, node.step_id, _render_unit(node), mark_width, width))
    return "\n".join(lines)


def _row(mark: str, step_id: str, what: str, mark_width: int, width: int) -> str:
    return f"  {mark:<{mark_width}} {step_id:<{width}} {what}".rstrip()


def _render_unit(unit: PlannedUnit) -> str:
    gate = _gate_words(unit.gate)
    if unit.run is not None:
        base = f"run {unit.run!r}"
        gate = "exit code"
    elif unit.check is not None:
        base = f"checks records: {unit.check!r}"
        gate = "no row"
    elif unit.input is not None:
        base = f"asks the operator (from {unit.input.from_})"
    elif unit.wait is not None and unit.until is not None:
        base = f"waits up to {unit.wait}, probing {unit.until.run!r} every {unit.until.every}"
    elif unit.wait is not None:
        base = f"waits {unit.wait}"
    elif unit.skipped:
        base = f"not in this pod: docket pod add {unit.role}"
        gate = ""
    elif unit.agent is not None:
        base = f"{unit.agent} (pinned agent)"
    else:
        base = unit.member_id or ""
        if unit.role != unit.step_id:
            base += f" (role {unit.role})"
    base += _render_on_suffix(unit.on)
    if unit.model:
        base += f" model {unit.model}"
    if unit.when:
        base += f" when {_render_when(unit.when)}"
    return f"{base}   gate: {gate}" if gate else base


def _render_when(when: dict[str, Any]) -> str:
    parts: list[str] = []
    if "changed" in when:
        parts.append(f"changed={when['changed']}")
    if "var" in when:
        parts.append(f"var={when['var']} is {when.get('is')}")
    if "memberPresent" in when:
        parts.append(f"memberPresent={when['memberPresent']}")
    return " ".join(parts)


def _render_on_suffix(on: dict[str, Any] | None) -> str:
    if not on:
        return ""
    parts = []
    for label, route in on.items():
        target = route.get("goto", "?") if isinstance(route, dict) else route
        parts.append(f"{str(label).upper()}: {target}")
    return " on " + ", ".join(parts)


def _gate_words(gate: _gates.Gate | None) -> str:
    """A gate in the words a person says it in; ``""`` for no gate."""
    if gate is None:
        return ""
    if isinstance(gate, _gates.MechanicalGate):
        return f"{gate.command!r}" if gate.command else "its verify command"
    if isinstance(gate, _gates.VerdictGate):
        passing = " or ".join(gate.pass_values)
        if gate.rework:
            return f"{passing} or send back to {gate.rework.to}"
        return f"{passing}"
    if isinstance(gate, _gates.ApprovalGate):
        return "operator approval"
    if isinstance(gate, _gates.ExternalGate):
        return f"external check {gate.command!r}"
    return "unknown"  # pragma: no cover - Gate is a closed discriminated union


# ── Verdict parsing (generic — any archetype's marker vocabulary) ───────────


def normalize_values(values: list[str], case_sensitive: bool) -> frozenset[str]:
    """Case-normalize a verdict gate's ``pass_values``/``rework.when`` list for
    membership testing, matching :func:`parse_verdict`'s own normalization."""
    return frozenset(values) if case_sensitive else frozenset(v.lower() for v in values)


# Markdown a model wraps around its marker line: stripped from the front (emphasis, headings,
# bullets, quotes, code ticks, then a "Verdict:" label) and from the back (emphasis, ticks, dots).
_LEADING_DECORATION = re.compile(r"^[\s*_#>`-]*(?:verdict[\s*_`]*:[\s*_`]*)?", re.IGNORECASE)
_TRAILING_DECORATION = re.compile(r"[\s*_`.]+$")
# Documented spellings of the built-in markers; each counts only as the whole line or before
# ":", "." or "-", and only where the gate's own pattern accepts the canonical word.
_ALIASES: tuple[tuple[str, str], ...] = (
    (r"approved", "APPROVE"),
    (r"request[ _]changes", "REQUEST-CHANGES"),
)


def _normalize_line(line: str, flags: int) -> str:
    """*line* without its markdown decoration, with a documented alias rewritten to its marker."""
    text = _TRAILING_DECORATION.sub("", _LEADING_DECORATION.sub("", line.strip()))
    for alias, canonical in _ALIASES:
        word = alias if flags & re.IGNORECASE else alias.upper()
        match = re.match(rf"{word}(?=$|[:.\-])", text, flags)
        if match:
            return canonical + text[match.end() :]
    return text


_PLAIN_ALTERNATION = re.compile(r"\(([A-Za-z0-9_-]+(?:\|[A-Za-z0-9_-]+)*)\)")


def verdict_values(gate: _gates.VerdictGate) -> tuple[str, ...]:
    """The values *gate* accepts, upper-case unless the gate is case-sensitive: the plain
    alternatives of its pattern's group, then any pass or rework value the pattern does not name."""
    found: list[str] = []
    group = _PLAIN_ALTERNATION.search(gate.pattern)
    if group:
        found.extend(group.group(1).split("|"))
    for value in (*gate.pass_values, *(gate.rework.when if gate.rework else ())):
        if normalize_values([value], gate.case_sensitive).isdisjoint(
            normalize_values(found, gate.case_sensitive)
        ):
            found.append(value)
    return tuple(found if gate.case_sensitive else (v.upper() for v in found))


def parse_verdict(gate: _gates.VerdictGate, output: str, declared: str | None = None) -> str | None:
    """The *declared* verdict of the hop's ``handoff`` call when the gate's pattern accepts it, else
    the last line of *output* the pattern matches at its start (decoration stripped), else ``None``;
    never a substring search."""
    flags = 0 if gate.case_sensitive else re.IGNORECASE
    compiled = re.compile(gate.pattern, flags)
    if declared is not None:
        match = compiled.match(declared.strip())
        if match:
            value = match.group(1)
            return value if gate.case_sensitive else value.lower()
    verdict: str | None = None
    for line in output.splitlines():
        if not line.strip():
            continue
        match = compiled.match(_normalize_line(line, flags))
        if match:
            value = match.group(1)
            verdict = value if gate.case_sensitive else value.lower()
    return verdict


# ── Parallel group execution: bounded pool, join semantics ──────────────────

T = TypeVar("T")

#: Default cap on concurrently-running children of one ``parallel`` group.
#: Hops are subprocess-bound (each is a real agent-turn subprocess), so this
#: is a real resource bound, not just a code-tidiness knob.
DEFAULT_MAX_PARALLEL_WORKERS = 4

# Trace writes from concurrent group children land on the same per-task
# tracefile (one session id per task) — observability/trace.py's append is not itself
# filelocked (it writes JSONL directly rather than through the store.py
# single-writer chokepoint, since appends are line-independent), so
# concurrent same-file writers need this to stay non-interleaved.
trace_write_lock = threading.Lock()


def run_group(
    children: tuple[PlannedUnit, ...],
    run_one: Callable[[PlannedUnit], T],
    *,
    max_workers: int = DEFAULT_MAX_PARALLEL_WORKERS,
) -> list[T]:
    """Run *children* concurrently via a bounded thread pool; join before returning.
    Returns results in *children*'s declaration order (not completion order), so
    callers fold them into a task's persisted ``hops[]`` deterministically regardless
    of which child finishes first. ``contextvars.copy_context()`` is propagated into
    each worker explicitly (``ThreadPoolExecutor.submit`` does not do this on its
    own) so a context-local like the executing run id still applies inside a
    fan-out; each child gets its *own* cloned ``Context`` rather than sharing one,
    since a single ``Context`` may only be entered by one call at a time -- sharing
    would raise once two children genuinely run concurrently. If any child raises,
    every other child is still joined (no sibling subprocess left orphaned) before
    the first exception is re-raised."""
    if not children:
        return []
    base_ctx = copy_context()
    results: list[T | None] = [None] * len(children)
    errors: list[BaseException] = []
    workers = max(1, min(max_workers, len(children)))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        future_to_index = {}
        for i, c in enumerate(children):
            child_ctx = base_ctx.run(copy_context)
            future_to_index[pool.submit(child_ctx.run, run_one, c)] = i
        for fut in as_completed(future_to_index):
            i = future_to_index[fut]
            try:
                results[i] = fut.result()
            except BaseException as exc:  # re-raised below, after every child is joined
                errors.append(exc)
    if errors:
        raise errors[0]
    return list(results)  # type: ignore[arg-type]  # every slot filled, or an error was raised
