from __future__ import annotations

import json as _json
from dataclasses import dataclass, field
from typing import Any

from docket.agent import context as _ctx
from docket.agent import ports as _rd
from docket.hops.application import capabilities as _capabilities
from docket.hops.application import manifest as _manifest
from docket.hops.application import verify_tool as _verify
from docket.hops.application.answer_render import render_answer_value
from docket.hops.application.base_view import base_commit_view
from docket.hops.application.handoff_tool import encode_values
from docket.hops.domain import gate_decisions as _decide
from docket.hops.gates.pre_hop import _apply_task_restrictions, _consult_budget_env, hop_model
from docket.kernel import brief as _brief
from docket.kernel import clock as _clock
from docket.kernel import handoff as _handoff
from docket.kernel.home import current_home
from docket.models.application import endpoint as _endpoint
from docket.pipeline.domain import gates as _gates
from docket.pipeline.domain import plan as _orch
from docket.tasks.application.actions import (
    approved_calls_for,
    mint_task_grant_pregrants,
    pregrants_for,
    refused_call_for,
)
from docket.tasks.application.answers import answers_of, consult_note
from docket.tasks.application.expiry import escalation_deadline
from docket.tasks.application.record import (
    UnitContext,
    claimed_worktree_dir,
    gate_did_not_pass,
    hop_env,
    is_gate_failure_carryover,
    set_current_hop,
    trace_locked,
)
from docket.tasks.domain.parts import Answer
from docket.tasks.domain.request import TaskRequest
from docket.tasks.domain.task import CurrentHop, HopResult, TaskRecord
from docket.teams import autonomy as _autonomy
from docket.teams import model_selection as _models
from docket.teams import network_posture as _network_posture
from docket.teams import pod_settings as _pod_settings
from docket.teams import prompts as _prompts
from docket.teams import role_schema as _role_schema
from docket.teams import roles as _archetypes
from docket.teams.models import WorkspaceKind
from docket.teams.prompts import LoadedPrompt
from docket.teams.settings import pod_approval_mode
from docket.teams.workspace import repo_map as _repo_map
from docket.teams.workspace.repo_view import RepoView


@dataclass
class _HopComposition:
    """Per-hop prompt-composition stats, recorded via the ``context_composed`` trace event."""

    description_bytes: int
    sections: list[dict[str, Any]] = field(default_factory=list)
    total_bytes: int = 0
    truncated: bool = False
    #: The token budget the carryover was fit to; ``None`` for the Lead, whose message has none.
    budget_tokens: int | None = None
    #: The prompt layers this hop's message was composed from, in order (``manifest.py``).
    layers: list[_manifest.Layer] = field(default_factory=list)


@dataclass(frozen=True)
class ComposedHop:
    """What composing a hop leaves for its persisted record: the prompt manifest, and the instant
    and cycle its own ``hop_started`` event carries (a parallel group's children each have theirs)."""

    manifest: dict[str, Any]
    started_at: str
    cycle: int


_VERIFY_SENTENCE = (
    "Your work is accepted only if `{}` exits 0. Run it with the `verify` tool and fix what it "
    "reports before you finish."
)


def _resolve_hop_instructions(
    role: str,
    project: str,
    rework_hop: HopResult | None,
    step_instructions: str,
    verify_cmd: str = "",
    view: RepoView | None = None,
    model_class: str | None = None,
) -> tuple[str, LoadedPrompt | None]:
    """This role's hop instruction text and the prompt it came from; a hop whose step has
    *verify_cmd* is told it, whatever its role."""
    prompt = _role_prompt(role, project, rework_hop, step_instructions, view, model_class)
    text = prompt.text if prompt is not None else ""
    if verify_cmd:
        text = "\n\n".join(p for p in (text, _VERIFY_SENTENCE.format(verify_cmd)) if p)
    return text, prompt


def _role_prompt(
    role: str,
    project: str,
    rework_hop: HopResult | None,
    step_instructions: str,
    view: RepoView | None = None,
    model_class: str | None = None,
    workdir: bool = False,
) -> LoadedPrompt | None:
    """The role's own prompt: the step's own override, else a built-in role's hop prompt (the
    first of the task's base commit, the pod overlay, the operator and what ships that holds
    it, the file of the hop's *model_class* before an ``any`` one), else a custom role's
    registry-resolved ``hopInstruction``. A *workdir* pod's Lead reads ``hop/lead-workdir`` while
    its archetype holds the shipped instruction."""
    if step_instructions:
        return _prompts.inline_prompt(role, "hop", step_instructions, "pipeline")
    if role == "lead" and workdir and _lead_instruction_is_shipped(project):
        return _prompts.resolve_prompt("hop", "lead-workdir", project=project)
    if role == "implementer":
        name = "implementer" if rework_hop is None else "implementer-rework"
        return _prompts.resolve_prompt(
            "hop", name, project=project, view=view, model_class=model_class
        )
    if role == "reviewer":
        return _prompts.resolve_prompt(
            "hop", role, project=project, view=view, model_class=model_class
        )
    # A custom role: its own archetype's `hopInstruction`, or one generated from its
    # `gateContract` (e.g. a verdict role's marker convention) --
    # see role-archetypes.spec.md ("Hop instructions"). An unrecognized
    # role name (absent from the registry) still gets no instruction,
    # matching today's behavior.
    archetype = _archetypes.load_registry(project).get(role)
    return _role_schema.resolve_hop_prompt(archetype) if archetype else None


#: The root line of a ``workdir``-kind pod, whose root is not a repository.
_WORKDIR_LINE = (
    "Working directory: the pod's working directory, the team's shared folder (your tools start "
    "there; give paths relative to it; the team's output goes there)."
)


def _task_root(task: TaskRecord, role: str, project: str) -> str:
    """The task's worktree as *role*'s hop is rooted in it, ``""`` for none: the Lead stays in the
    pod's codebase or folder, unless the worktree is the task's own folder."""
    worktree = claimed_worktree_dir(task)
    if role == "lead" and not _pod_settings.is_task_folder(project, worktree):
        return ""
    return worktree


#: The root line of a ``workdir``-kind pod that gives each task its own folder.
_TASK_FOLDER_LINE = (
    "Working directory: this task's own folder, empty when the task began (your tools start there; "
    "give paths relative to it). It is shared with no other task and removed when the task ends, so "
    "what must outlive the task goes in your reply."
)


def _where_block(task: TaskRecord, role: str, project: str, root: str) -> tuple[str, bool]:
    """The lines that say where the hop's tools start and what they reach (``_reach_block``), and
    whether the pod is ``workdir``-kind (every member of a pod shares its kind, which the Lead's
    metadata records); ``("", False)`` when no root resolves."""
    if not root:
        return "", False
    workdir = bool(project) and _pod_settings.workspace_kind(project) == WorkspaceKind.workdir
    if workdir and _pod_settings.is_task_folder(project, claimed_worktree_dir(task)):
        line = _TASK_FOLDER_LINE
    else:
        line = _WORKDIR_LINE if workdir else _repo_map.WORKING_DIRECTORY_LINE
    reach = _reach_block(task, role, project, root, workdir)
    return "\n".join(part for part in (line, reach) if part), workdir


def _reach_block(task: TaskRecord, role: str, project: str, root: str, workdir: bool) -> str:
    """The lines that state what *role*'s hop can reach in *project*: its working folder *root* (a
    ``workdir`` pod only), the network, the web and the record sets it may write. Each fact is the
    one ``GET /pods/<pod>`` serves, read from the same module; ``""`` for a hop with no pod."""
    if not project:
        return ""
    mode, scope = _pod_settings.effective_network(project)
    restrictions = task.restrictions
    mode = _decide.hop_network(mode, restrictions.network if restrictions is not None else None)
    if mode == "open":
        network = "open"
    elif _network_posture.network_posture(
        mode, scope, jailed=_network_posture.jail_enforces()
    ).enforced:
        network = "none, enforced by the jail"
    else:
        network = "none, not enforced: isolation is off"
    reach = _capabilities.member_capabilities(project, role)
    hosts = reach.get("fetchDomains") or []
    if not hosts:
        web = "no web access"
    else:
        named = "any public host" if _pod_settings.FETCH_ANY in hosts else ", ".join(hosts)
        web = f"fetch reads {named}, outside the jail"
    records = ", ".join(reach["records"]["write"]) or "none"
    return "\n".join(
        [
            *([f"Working folder: {root}"] if workdir else []),
            f"Network: {network}",
            f"Web: {web}",
            f"Records you may write: {records}",
        ]
    )


def _lead_instruction_is_shipped(project: str) -> bool:
    """Whether *project*'s `lead` archetype still holds the shipped `hop/lead` instruction."""
    lead = _archetypes.load_registry(project).get("lead")
    return lead is not None and lead.hop_instruction == _prompts.shipped_prompt("hop", "lead").text


def _layers_of(
    role: str, project: str, hop_prompt: LoadedPrompt | None, task_section: str = ""
) -> list[_manifest.Layer]:
    """The identity layer of *role*, the composed ``## Task`` section when it has one and its
    *hop_prompt*, as far as each exists."""
    identity = _manifest.identity_layer(role, project)
    task = _prompts.inline_prompt("task", "task", task_section, "task") if task_section else None
    return [
        *([identity] if identity is not None else []),
        *([_manifest.Layer("task", task)] if task is not None else []),
        *([_manifest.Layer("hop", hop_prompt)] if hop_prompt is not None else []),
    ]


def _render_gate_reasons(reasons: list[dict[str, Any]]) -> str:
    """An external gate's screened reasons, one block per reason: ``- [severity] path:line
    summary`` and an indented ``detail`` line when there is one."""
    lines: list[str] = []
    for r in reasons:
        where = str(r.get("path") or "")
        if where and r.get("line") is not None:
            where = f"{where}:{r['line']}"
        head = " ".join(p for p in (f"[{r['severity']}]" if r.get("severity") else "", where) if p)
        lines.append(f"- {head} {r['summary']}" if head else f"- {r['summary']}")
        if r.get("detail"):
            lines.append(f"  {r['detail']}")
    return "\n".join(lines)


def _gate_failed_section(
    step_id: str, output_tail: str, reasons: str = "", operator_answer: str = ""
) -> str:
    """The one place the ``--- GATE FAILED: <step id> ---`` section is written: the header, the
    external gate's rendered *reasons* if any, else the routed hop's redacted output tail, then
    the operator's answer when a human sent the task back. Ends with a newline."""
    answer = f"Operator answer:\n{operator_answer}\n" if operator_answer else ""
    return f"--- GATE FAILED: {step_id} ---\n{reasons or output_tail}\n{answer}"


def _gate_report(prior: list[HopResult], step_id: str) -> str:
    """What the latest gate on *step_id* reported when it did not pass: its rendered reasons,
    else its redacted output tail; empty when that gate passed or never ran."""
    for h in reversed(prior):
        if (h.step_id or h.role) != step_id:
            continue
        if h.verify is None or not gate_did_not_pass(h.verify):
            return ""
        reasons = h.verify.get("reasons")
        if isinstance(reasons, list) and reasons:
            return _render_gate_reasons(reasons)
        return str(h.verify.get("outputTail", ""))
    return ""


def _compose_gate_failed(
    hop: HopResult, budget_tokens: int, comp: _HopComposition, operator_answer: str = ""
) -> str:
    """The ``GATE FAILED`` section for *hop*: its persisted, redacted external reasons, else
    its ``verify.outputTail`` (never raw output), fit to *budget_tokens* and recorded in *comp*
    as role ``gate_failed``. Unlike a verdict rework hop, *hop* stays in the generic carryover
    loop: its own output is still prior context and only the gate's failure is new."""

    assert hop.verify is not None
    reasons = hop.verify.get("reasons")
    rendered = _render_gate_reasons(reasons) if isinstance(reasons, list) and reasons else ""
    raw_tail = rendered or str(hop.verify.get("outputTail", ""))
    tail, truncated = _ctx.truncate_summary(raw_tail, budget_tokens)
    comp.sections.append(
        {
            "role": "gate_failed",
            "original_bytes": len(raw_tail.encode("utf-8")),
            "sent_bytes": len(tail.encode("utf-8")),
            "truncated": truncated,
            "dropped_fields": [],
        }
    )
    comp.truncated = comp.truncated or truncated
    step_id = hop.step_id or hop.role
    if rendered:
        return _gate_failed_section(step_id, "", tail, operator_answer)
    return _gate_failed_section(step_id, tail, operator_answer=operator_answer)


def _latest_brief_hop_index(prior: list[HopResult]) -> int | None:
    """The most recent prior hop whose artifact carries a Lead intake brief, or ``None`` --
    the Implementer's own view (``_hop_message``) replaces that one hop's carryover
    entirely, so only the latest match (not every brief-bearing hop) matters here."""
    index: int | None = None
    for i, h in enumerate(prior):
        if h.artifact is not None and h.artifact.brief is not None:
            index = i
    return index


def _brief_text(prior: list[HopResult]) -> str | None:
    """The words of the latest Lead brief in *prior* a path can be named in; ``None`` without one."""
    index = _latest_brief_hop_index(prior)
    artifact = prior[index].artifact if index is not None else None
    brief = artifact.brief if artifact is not None else None
    if brief is None:
        return None
    parts = (brief.objective, *brief.acceptance, *brief.context, *brief.constraints)
    return " ".join([*parts, *brief.assumptions, *brief.resources])


def _request_lines(request: TaskRequest) -> str:
    """The structured request as labelled lines in one fixed order; only the fields set."""
    lines: list[str] = []
    for label, value in (
        ("Objective", request.objective),
        ("Done when", request.done_when),
        ("Acceptance", request.acceptance),
        ("Constraints", request.constraints),
        ("Risk", request.risk),
        ("Answers", [_json.dumps(a, sort_keys=True) for a in request.answers or []] or None),
        ("Verify", request.verify),
        ("Kind", request.kind),
        ("Paths", request.paths),
    ):
        if isinstance(value, list):
            lines.append(f"{label}:\n" + "\n".join(f"- {item}" for item in value))
        elif value is not None:
            lines.append(f"{label}: {value}")
    return "\n".join(lines)


def _task_section(
    task: TaskRecord, desc: str, root: str, prior: list[HopResult], *, workdir: bool = False
) -> str:
    """The ``## Task`` section: the description, the structured request when the task has one,
    and a map bounded by the Lead's brief and the request's paths (capped when neither exists, none
    on a *workdir* pod). Only the description, the request, the brief and the base commit feed it."""
    request = task.task
    brief_text = _brief_text(prior)
    paths = " ".join(request.paths or []) if request is not None else ""
    if not root or workdir:
        repo_map = ""
    elif brief_text is None and not paths:
        repo_map = _repo_map.capped_map(root)
    else:
        base = task.worktree.base_commit if task.worktree is not None else ""
        repo_map = _repo_map.bounded_map(root, base, f"{brief_text or ''} {paths}")
    head = f"## Task\n{desc}"
    if request is not None and (lines := _request_lines(request)):
        head = f"{head}\n\n{lines}"
    return "\n\n".join(p for p in (head, repo_map) if p)


def _date_line() -> str:
    """The one line that tells a hop today's date (UTC): a date, never a time, so two messages of
    a task built the same day are byte-equal, and never in the identity layer, which is cached."""
    return f"Today is {_clock.today().isoformat()} (UTC)."


def _role_budget(role: str, project: str, model: str) -> int:
    """The token budget *role*'s message is fit to, widened by the window of the receiving *model*."""
    window, max_output = _endpoint.handoff_window(model)
    return _ctx.budget_for_role(
        role, project=project, context_window_tokens=window, max_output_tokens=max_output
    )


def _lead_message(
    task: TaskRecord,
    desc: str,
    project: str,
    step_instructions: str,
    root: str,
    root_line: str,
    workdir: bool,
) -> tuple[str, _HopComposition]:
    """The Lead's message: its instruction, the description, the date line, then the working
    directory and its map, then the operator's answers. It has no section headings."""
    lead_prompt = _role_prompt("lead", project, None, step_instructions, workdir=workdir)
    lead_instruction = lead_prompt.text if lead_prompt is not None else ""
    message = f"{lead_instruction}\n\n{desc}" if lead_instruction else desc
    message = f"{message}\n\n{_date_line()}"
    if root:
        lead_map = "" if workdir else _repo_map.capped_map(root)
        message = f"{message}\n\n{root_line}" + (f"\n{lead_map}" if lead_map else "")
    answers_block = _render_operator_answers(answers_of(task))
    if answers_block:
        message = f"{message}\n\n## Operator answers\n{answers_block}"
    comp = _HopComposition(
        description_bytes=len(desc.encode("utf-8")), total_bytes=len(message.encode("utf-8"))
    )
    comp.layers = _layers_of("lead", project, lead_prompt)
    return message, comp


def _hop_message(
    task: TaskRecord,
    role: str,
    prior: list[HopResult],
    rework_hop: HopResult | None = None,
    step_instructions: str = "",
    project: str = "",
    verify_cmd: str = "",
    model_class: str | None = None,
    model: str = "",
) -> tuple[str, _HopComposition]:
    """Build one role's message via ``agent/context.py``'s token-budget compiler (see
    pod-dispatch.spec.md, "Bounded hop prompts"). The task description is never truncated;
    each prior artifact is fit to a per-role share, shedding ``DROP_ORDER`` fields before
    ``summary``, which is only ever truncated with a marker, never silently dropped.
    *rework_hop* gets the implementer's full carryover budget in its own section, deliberately
    excluded from the generic per-hop loop (not left to recency ranking) since it addresses
    what the rework hop exists for. Returns the message plus a ``_HopComposition``.

    *step_instructions*, when non-empty, is this step's own already-interpolated
    ``instructions`` (pipeline-format.spec.md) -- it replaces whatever instruction text the
    target role would otherwise carry, for every role including the Lead (a built-in's own
    instruction text, or a custom role's own ``hopInstruction``/generated fallback, see
    role-archetypes.spec.md). *verify_cmd* is the Implementer's check; *model* the receiver."""
    desc = task.description.strip()
    worktree = _task_root(task, role, project)
    root = _repo_map.resolve_root(worktree, project, role)
    root_line, workdir = _where_block(task, role, project, root)
    if role == "lead":
        return _lead_message(task, desc, project, step_instructions, root, root_line, workdir)

    instructions, hop_prompt = _resolve_hop_instructions(
        role,
        project,
        None if is_gate_failure_carryover(rework_hop) else rework_hop,
        step_instructions,
        verify_cmd,
        base_commit_view(task.worktree, worktree),
        model_class,
    )

    # What is left of the role's budget after the task description and the fixed instruction
    # footer (never shed) is what the carryover may spend, so "the message fits its budget" is
    # checkable.
    task_section = _task_section(task, desc, root, prior, workdir=workdir)
    date_line = _date_line()
    reserved_tokens = sum(
        _rd.estimate_tokens(t) for t in (task_section, instructions, root_line, date_line)
    )
    role_budget = _role_budget(role, project, model)
    carryover_budget = max(role_budget - reserved_tokens, 0)

    lines = [task_section, "", "## Hop", date_line] + ([root_line, ""] if root_line else [])
    comp = _HopComposition(description_bytes=len(desc.encode("utf-8")), budget_tokens=role_budget)
    comp.layers = _layers_of(role, project, hop_prompt, task_section)

    gate_failed_hop = rework_hop if is_gate_failure_carryover(rework_hop) else None
    if gate_failed_hop is not None:
        # Resumed right behind an operator's answer: that answer is what the human decided.
        answered = bool(prior) and prior[-1].role == "operator"
        answer = _render_operator_answers(answers_of(task)[-1:]) if answered else ""
        lines.append(_compose_gate_failed(gate_failed_hop, carryover_budget, comp, answer))
    elif rework_hop is not None and rework_hop.output:
        # Rendered from the hop's *artifact*, not its raw output, so this
        # reflects the same structured content (see `render()`'s own
        # "Verdict: ..." line, added when the artifact carries one) the next
        # hop actually reasons about. Attributed to whichever step actually
        # drove the rework — not hardcoded to "reviewer" — so a custom
        # pipeline's rework source (any role with a verdict gate's `rework`
        # edge) is named correctly too.
        assert rework_hop.artifact is not None
        compiled = _ctx.compile_artifact(rework_hop.artifact, carryover_budget)
        comp.sections.append(
            {
                "role": "rework",
                "original_bytes": len(rework_hop.artifact.render().encode("utf-8")),
                "sent_bytes": len(compiled.text.encode("utf-8")),
                "truncated": compiled.truncated,
                "dropped_fields": list(compiled.dropped_fields),
            }
        )
        comp.truncated = comp.truncated or compiled.truncated
        lines.append(
            f"--- REWORK REQUIRED: {rework_hop.role} requested changes ---\n{compiled.text}\n"
        )

    last_index = len(prior) - 1
    # The Implementer's own view of the latest brief-bearing hop (almost always the
    # Lead's) replaces that hop's carried-forward prose entirely -- see the loop below.
    latest_brief_index = _latest_brief_hop_index(prior) if role == "implementer" else None
    # Iterate in the original chronological order (oldest first), so message
    # *layout* stays stable and only *content* varies with the budget. Only
    # the per-hop budget is recency-aware: rank counts back
    # from the most recent hop (rank 0), so `context.hop_share` gives it the
    # biggest share.
    for i, h in enumerate(prior):
        # A silent command step that changed the tree has no output but carries its diff.
        silent = not h.output and not (h.artifact is not None and h.artifact.diff)
        if silent or (h is rework_hop and gate_failed_hop is None):
            continue
        rank = last_index - i
        hop_budget = _ctx.hop_share(rank, carryover_budget)
        # The *artifact* is what gets carried forward and budgeted — not
        # the hop's raw output — so the budget bounds the same structured
        # content the next hop actually reasons about.
        assert h.artifact is not None
        if i == latest_brief_index:
            # The Implementer sees the Lead's typed brief in place of its prose
            # preamble -- never both -- so it reasons from the same structured
            # objective/acceptance/resources a human reviewing the task would.
            assert h.artifact.brief is not None
            brief_text = _handoff.render_brief(h.artifact.brief)
            comp.sections.append(
                {
                    "role": h.role,
                    "original_bytes": len(h.artifact.render().encode("utf-8")),
                    "sent_bytes": len(brief_text.encode("utf-8")),
                    "truncated": False,
                    "dropped_fields": [],
                }
            )
            lines.append(f"## Brief\n{brief_text}\n")
            continue
        compiled = _ctx.compile_artifact(h.artifact, hop_budget)
        comp.sections.append(
            {
                "role": h.role,
                "original_bytes": len(h.artifact.render().encode("utf-8")),
                "sent_bytes": len(compiled.text.encode("utf-8")),
                "truncated": compiled.truncated,
                "dropped_fields": list(compiled.dropped_fields),
            }
        )
        comp.truncated = comp.truncated or compiled.truncated
        lines.append(f"--- {h.role} output ---\n{compiled.text}\n")
    if instructions:
        lines.append(instructions)
    message = "\n".join(lines)
    comp.total_bytes = len(message.encode("utf-8"))
    return message, comp


# Rough character budget for the Lead's "## Operator answers" section, expressed here as a
# token budget for `_ctx.truncate_summary`, which only ever bounds bytes -- ASCII text keeps
# the two close enough for a "capped near N characters" guarantee, never an exact one.
_ANSWERS_CHAR_BUDGET = 4000


def _render_operator_answers(answers: list[Answer]) -> str:
    """Render ``answers[]`` as ``Q: ...\\nA: ...`` blocks, oldest first, capped near
    ``_ANSWERS_CHAR_BUDGET`` characters with a visible truncation marker. Empty when the task
    carries no answers yet."""
    if not answers:
        return ""
    blocks = [f"Q: {entry.message.strip()}\nA: {render_answer_value(entry)}" for entry in answers]
    text = "\n\n".join(blocks)
    budget_tokens = _ANSWERS_CHAR_BUDGET // current_home().context_bytes_per_token
    capped, _truncated = _ctx.truncate_summary(text, budget_tokens)
    return capped


def _approval_note(task_id: str, role: str) -> str:
    """What a hop re-run after a person decided on a call it parked is told: the session still holds
    the refusal that parked it. An approved call is to be issued again; a refused one is not."""
    approved = approved_calls_for(task_id, role)
    if approved:
        calls = "\n".join(f"- {call.tool}: {call.summary}" for call in approved)
        return (
            "\n\nA person approved the call you were refused earlier in this conversation:\n"
            f"{calls}\n"
            "The refusal no longer applies. Issue the same call again now, with the same arguments; "
            "it runs once without asking.\n"
        )
    refused = refused_call_for(task_id, role)
    if refused is not None:
        return (
            f"\n\nA person refused your call: {refused.tool}: {refused.summary}\n"
            "Do not issue it again.\n"
        )
    return ""


def _compose_hop(
    ctx: UnitContext,
    node: _orch.PlannedUnit,
    role: str,
    member_id: str,
    prior_snapshot: list[HopResult],
    rework_hop: HopResult | None,
) -> tuple[str, dict[str, str] | None, ComposedHop]:
    """Build this hop's prompt/environment, its prompt manifest and the start its ``hop_started``
    event carries, and emit its ``context_composed``/``tool_call`` trace pair. A downstream hop's message gets an extra checkout note naming the real
    implementation worktree, when allocated -- see pod-dispatch.spec.md ("Downstream worktree continuity")."""
    step_override = ctx.step_instructions.get(node.step_id, "")
    verify_plan = None if role == "lead" else _verify.plan_for_hop(ctx, node, member_id)
    receiver = hop_model(node, member_id)
    message, composition = _hop_message(
        ctx.task,
        role,
        prior_snapshot,
        rework_hop,
        step_instructions=step_override,
        project=ctx.project,
        verify_cmd=verify_plan.command if verify_plan is not None else "",
        model_class=_models.model_class_of(receiver),
        model=receiver,
    )
    message += consult_note(ctx.task, node.step_id) + _approval_note(ctx.task_id, role)
    pipeline_worktree = _task_root(ctx.task, role, ctx.project)
    if pipeline_worktree:
        # The task block already names the checkout as the working directory.
        checkout_note = ""
        if role != "implementer" and isinstance(node.gate, _gates.VerdictGate):
            checkout_note = (
                "\nYour final message must still end with the verdict marker as its LAST "
                "line, with nothing else on that line.\n"
            )
        message += checkout_note
        composition.total_bytes += len(checkout_note.encode("utf-8"))
    trace_locked(
        ctx.project,
        ctx.session_id,
        role,
        "context_composed",
        _json.dumps(
            {
                "hop": role,
                "description_bytes": composition.description_bytes,
                "sections": composition.sections,
                "total_bytes": composition.total_bytes,
                "truncated": composition.truncated,
                "budget_tokens": composition.budget_tokens,
            }
        ),
    )
    trace_locked(
        ctx.project,
        ctx.session_id,
        role,
        "tool_call",
        _json.dumps({"hop": role, "agent": member_id}),
    )
    planned_model = hop_model(node, member_id)
    cycle = ctx.cycle
    started_at = _clock.iso()
    set_current_hop(
        ctx.project,
        ctx.task_id,
        CurrentHop(
            step_id=node.step_id,
            role=role,
            member=member_id,
            model=planned_model,
            started_at=started_at,
            cycle=cycle,
        ),
    )
    trace_locked(
        ctx.project,
        ctx.session_id,
        role,
        "hop_started",
        _json.dumps(
            {
                "task": ctx.task_id,
                "step": node.step_id,
                "role": role,
                "member": member_id,
                "model": planned_model,
                "provider": planned_model.partition("/")[0] if "/" in planned_model else "",
                "cycle": cycle,
                "attempt": 1,
            }
        ),
    )
    env = hop_env(member_id, role)
    if verify_plan is not None:
        env = {**(env or {}), _rd.DOCKET_VERIFY_PLAN: _verify.plan_env_value(verify_plan)}
    if pipeline_worktree:
        env = dict(env or {})
        env[_rd.PIPELINE_WORKTREE_ENV] = pipeline_worktree
    level = _autonomy.effective_level(ctx.project, ctx.task.autonomy)
    resolved_mode = pod_approval_mode(ctx.project, caller_default=ctx.approval_default)
    if _autonomy.table_denies_approval(ctx.project, level):
        # The level says nobody is asked: the call is refused, not parked or waited on.
        resolved_mode = "refuse"
    if _autonomy.consult_mode_for(ctx.project, level) == "decide" and not _pod_settings.is_explicit(
        ctx.project, "consultMode"
    ):
        # The level decides alone; a pod that sets `consultMode` itself is read by the driver.
        env = {**(env or {}), _rd.DOCKET_CONSULT_MODE: "decide"}
    if resolved_mode in ("refuse", "park"):
        # Same internal-env route as PIPELINE_WORKTREE_ENV: DocketDriver pops this before the tool env
        # reaches ToolContext, so it is never a real tool-visible variable.
        env = dict(env or {})
        env[_rd.DOCKET_APPROVAL_MODE] = resolved_mode
        if resolved_mode == "park":
            # This hop's own deadline for a call it parks (ADR 0016 SS2) --
            # popped by DocketDriver into ToolContext.approval_expires_at,
            # stamped on the parked record by governance/gate.py's `_park`.
            # Computed fresh per hop (not once per task) so a long-running
            # earlier hop never shortens a later one's window.
            env[_rd.DOCKET_APPROVAL_EXPIRES_AT] = escalation_deadline(
                ctx.project, ctx.task, "approval"
            )
    if ctx.approval_timeout is not None:
        env = dict(env or {})
        env[_rd.DOCKET_APPROVAL_TIMEOUT] = str(ctx.approval_timeout)
    if _manifest.offers_handoff(composition.layers):
        env = {**(env or {}), _rd.DOCKET_HANDOFF: "1"}
    if isinstance(node.gate, _gates.VerdictGate):
        env = dict(env or {})
        env[_rd.DOCKET_VERDICT_VALUES] = encode_values(
            _orch.verdict_values(node.gate), node.gate.case_sensitive
        )
    env = {**(env or {}), _rd.DOCKET_HOP_STEP: node.step_id}
    if node.tools is not None:
        env = {**(env or {}), _rd.DOCKET_HOP_TOOLS: _json.dumps(list(node.tools))}
    env = _consult_budget_env(ctx, env)
    env = _apply_task_restrictions(ctx, env)
    pregrants_raw = [*pregrants_for(ctx.task_id), *mint_task_grant_pregrants(ctx, role)]
    if pregrants_raw:
        # Every call this task's human has already approved and nothing has spent yet (ADR 0016
        # SS2). `consume_pregrant` is single-use and atomic, so a call another turn spends in
        # the meantime carries no live effect; the list only ever lets an exact-match call
        # through without asking again.
        env = dict(env or {})
        env[_rd.DOCKET_PREGRANTS] = _json.dumps(pregrants_raw)
    manifest = _manifest.build_manifest(composition.layers, planned_model)
    return message, env, ComposedHop(manifest, started_at, cycle)


def _brief_from_step(prior: list[HopResult], step_id: str) -> _brief.TaskBrief | None:
    """The most recent *step_id* hop's parsed brief, or ``None`` -- a plain-text hop, a
    step that never ran, or a Lead reply with no parseable brief all degrade the same way."""
    for h in reversed(prior):
        if h.step_id == step_id and h.artifact is not None and h.artifact.brief is not None:
            return h.artifact.brief
    return None


def _brief_questions_schema(questions: list[str]) -> dict[str, Any]:
    """One string property per brief question (``q1``..``qn``, ``title`` = the question
    text), every one required -- the richer schema an intake brief's own questions earn
    over the generic single free-text ``answer`` property."""
    properties = {f"q{i}": {"type": "string", "title": q} for i, q in enumerate(questions, 1)}
    return {"type": "object", "properties": properties, "required": list(properties)}
