"""The inbox command: everything across every pod that needs a human.

A plain call advances a durable cursor so a repeat call shows only newly finished tasks;
--peek reads without advancing it and --since overrides the stored cursor for one call.
"""

from __future__ import annotations

import textwrap
from collections.abc import Sequence
from typing import Any

import typer
from rich.markup import escape

from docket.interfaces.cli.commands import contract as _contract
from docket.interfaces.cli.commands import status as _status
from docket.interfaces.cli.commands import task_render as _task_render
from docket.interfaces.cli.render import text, ui
from docket.interfaces.cli.render.escalation import answer_command, decision_line, options_line
from docket.kernel import clock as _clock
from docket.kernel.home import current_home
from docket.kernel.operator_contract import EscalationView, InboxView, TaskView
from docket.operator import (
    MemoryItem,
    build_inbox,
    escalation_views,
    pending_memory,
    render_escalation,
    task_view,
)
from docket.platform import read_json, write_json
from docket.tasks.application.actions import approved_ready
from docket.tasks.application.repository import TaskRepository

# The operator's own terminal sees everything the pause carries.
_LEVEL = "full"
APPROVED_READY = "approved_ready"
NEEDS_MEMORY = "needs_memory_approval"

_APPROVE = "docket task answer {id} --option approve_once"
_TASK_STATES = {
    "waiting_approval": ("needs_approval", _APPROVE),
    "waiting_input": ("needs_answer", "docket task answer {id}"),
    "blocked": ("blocked", "docket task retry {id}"),
    "failed": ("failed", "docket task retry {id}"),
    "done": ("done", "docket task show {id}"),
    "running": ("running", "docket task show {id}"),
}


def _read_cursor() -> str | None:
    since = read_json(current_home().inbox_cursor_file).get("since")
    return str(since) if since else None


def _write_cursor(value: str) -> None:
    write_json(current_home().inbox_cursor_file, {"since": value})


def _approved_ready_tasks() -> list[TaskView]:
    """Pending tasks whose approval was granted: nothing is left but ``docket run``."""
    out: list[TaskView] = []
    for project in _status.pod_ids():
        for record in TaskRepository.for_pod(project).list():
            if approved_ready(record):
                out.append(task_view(project, record.model_dump(by_alias=True, mode="json")))
    return out


def _state_and_command(item: TaskView | EscalationView, *, ready: bool = False) -> tuple[str, str]:
    """The item's state word and the one command that moves it forward."""
    if isinstance(item, EscalationView):
        if item.kind in ("consult", "input"):
            return "needs_answer", f"docket task answer {item.id}"
        return "needs_approval", _APPROVE.format(id=item.id)
    if ready:
        return APPROVED_READY, f"docket run --pod {item.pod}"
    state, command = _TASK_STATES.get(item.status, (item.status, "docket task show {id}"))
    return state, command.format(id=item.id)


def _as_dict(item: TaskView | EscalationView, *, ready: bool = False) -> dict[str, Any]:
    state, command = _state_and_command(item, ready=ready)
    row = item.model_dump(by_alias=True, mode="json")
    row.update(state=state, command=command)
    return row


def _memory_command(item: MemoryItem) -> str:
    return f"docket pod memory approve {item.id} --pod {item.pod}"


def _memory_dict(item: MemoryItem) -> dict[str, Any]:
    return {
        "kind": "memory",
        "pod": item.pod,
        "id": item.id,
        "entryKind": item.kind,
        "subject": item.subject,
        "note": item.note,
        "reason": item.reason,
        "task": item.task,
        "state": NEEDS_MEMORY,
        "command": _memory_command(item),
    }


def _escalation_command(escalation: EscalationView) -> str:
    """The one command that answers *escalation* from a terminal."""
    if escalation.kind in ("consult", "input"):
        return f"docket task answer {escalation.task}"
    if escalation.kind == "wait":
        return f"docket task answer {escalation.id} --option resume"
    return f"docket task answer {escalation.id} --option approve_once"


def _json_view(view: InboxView, ready: list[TaskView], memory: list[MemoryItem]) -> dict[str, Any]:
    body: dict[str, Any] = view.model_dump(by_alias=True, mode="json")
    for row, escalation in zip(body["escalations"], view.escalations, strict=True):
        row["command"] = _escalation_command(escalation)
    body["needsYou"] = (
        [_as_dict(i) for i in view.needs_you]
        + [_as_dict(t, ready=True) for t in ready]
        + [_memory_dict(m) for m in memory]
    )
    for key, items in (
        ("failed", view.failed),
        ("doneSince", view.done_since),
        ("running", view.running),
    ):
        body[key] = [_as_dict(i) for i in items]
    return body


def _say(line: str, *, markup: bool = False) -> None:
    ui.console.print(line, markup=markup)


def _block(prefix: str, body: str, *, width: int | None = None) -> str:
    """`prefix` before the first line; every later line, wrapped or not, aligned under the text
    after it. A word longer than the room (a command) is never broken."""
    room = max((width or ui.console.width) - len(prefix), 20)
    lines: list[str] = []
    for paragraph in body.split("\n"):
        lines.extend(
            textwrap.wrap(paragraph, room, break_long_words=False, break_on_hyphens=False) or [""]
        )
    return prefix + ("\n" + " " * len(prefix)).join(lines)


def _head(ident: str, pod: str, label: str, *, width: int | None = None) -> str:
    """An item's first line as markup: ``  <id>  <pod>  <label>``, the label wrapped under
    itself, at the column where it starts."""
    lead = f"  {ident}  {pod}  "
    wrapped = _block(lead, label, width=width)
    return f"  {ui.styled('accent', ident)}  {escape(pod)}  {escape(wrapped[len(lead) :])}"


def _why_failed(item: TaskView, stored: Sequence[EscalationView]) -> str:
    """Why *item* failed, in the words ``task show`` uses, the unanswered approvals counted
    (``stored`` is every escalation record, settled ones too)."""
    mine = [e for e in stored if e.task == item.id]
    return _task_render.failure_reason(item.reason or "no reason recorded", mine, brief=True)


def _render_memory(item: MemoryItem) -> None:
    _say(_head(item.id, item.pod, f"memory {item.kind}"), markup=True)
    _say(_block("    ", f"{item.subject}: {item.note}"))
    if item.reason:
        _say(_block("    why held: ", item.reason))
    _say(_block("    approve: ", _memory_command(item)))
    _say(
        _block(
            "    refuse:  ", f'docket pod memory refuse {item.id} --pod {item.pod} --reason "<why>"'
        )
    )


def _render_call(pause: EscalationView, escalations: list[EscalationView]) -> None:
    """Every pending question of the multi-question ``consult`` call *pause* belongs to, in
    question order, each with the command that answers that one question by its escalation id."""
    parts = [e for e in escalations if e.id == pause.id or pause.shares_consult_call(e)]
    for part in sorted(parts, key=lambda e: e.part.index if e.part else 0):
        rendered = render_escalation(part, _LEVEL)
        label = f"{part.part.index}/{part.part.count}" if part.part else ""
        _say(_block(f"    Q {label}: ", rendered.prompt or ""))
        if rendered.options:
            _say(_block("    options: ", options_line(rendered.options)))
        _say(_block("    answer: ", answer_command(part.id, rendered.options)))


def _render_pause(item: TaskView | EscalationView, escalations: list[EscalationView]) -> None:
    """What the pause an item waits on asks and the commands that answer it."""
    pause = (
        item
        if isinstance(item, EscalationView)
        else next((e for e in escalations if e.id == item.escalation), None)
    )
    if pause is None:
        return
    rendered = render_escalation(pause, _LEVEL)
    if pause.kind == "wait":
        _say(f"    waiting until {text.clock(pause.expires_at) if pause.expires_at else '-'}")
        _say(_block("    resume:  ", f"docket task answer {pause.id} --option resume"))
        return
    if pause.kind == "consult" and pause.part is not None and pause.part.count > 1:
        _render_call(pause, escalations)
        return
    ref = text.short(item.id) if isinstance(item, TaskView) else pause.id
    if pause.kind in ("consult", "input"):
        _say(_block("    Q: ", rendered.prompt or ""))
        if rendered.options:
            _say(_block("    options: ", options_line(rendered.options)))
        asked = text.short(item.id) if isinstance(item, TaskView) else pause.task or pause.id
        _say(_block("    answer: ", answer_command(asked, rendered.options)))
        return
    if rendered.prompt:
        _say(_block("    asks: ", rendered.prompt))
    _say(_block("    approve: ", f"docket task answer {ref} --option approve_once"))
    _say(_block("    deny:    ", f"docket task answer {ref} --option deny"))


def _render_item(
    item: TaskView | EscalationView,
    *,
    ready: bool = False,
    escalations: list[EscalationView] | None = None,
    stored: Sequence[EscalationView] = (),
) -> None:
    state, command = _state_and_command(item, ready=ready)
    if isinstance(item, EscalationView):
        _say(_head(item.id, item.pod, f"{item.kind} by {item.role}"), markup=True)
        _render_pause(item, escalations or [])
        return
    label = item.description or item.reason or state.replace("_", " ")
    _say(_head(text.short(item.id), item.pod, label), markup=True)
    if item.status == "failed":
        _say(_block("    why: ", _why_failed(item, stored)))
    if state in ("needs_approval", "needs_answer") and item.escalation:
        _render_pause(item, escalations or [])
    else:
        _say(_block("    next: ", command.replace(item.id, text.short(item.id))))


def _render_decided(view: EscalationView) -> None:
    """One decision the pod took alone, with the task it belongs to."""
    rendered = render_escalation(view, _LEVEL)
    task = f" for {text.short(view.task)}" if view.task else ""
    _say(_head(view.id, view.pod, f"decided {view.kind}{task}"), markup=True)
    if rendered.prompt:
        _say(_block("    ", rendered.prompt))
    _say(_block("    ", decision_line(view)))


def cmd_inbox(
    json_out: bool = typer.Option(False, "--json", help="Emit JSON"),
    since: str | None = typer.Option(
        None, "--since", help="Show tasks finished after this ISO time; leaves the cursor alone"
    ),
    peek: bool = typer.Option(False, "--peek", help="Read without advancing the cursor"),
) -> None:
    """List what needs you across every pod: approvals, questions, failures, finished work.

    Every item carries the exact docket command that moves it forward. A plain call advances
    a cursor so a repeat call shows only newly finished tasks; --peek and --since do not.

    Example: docket inbox --peek
    """
    view = build_inbox(now=_clock.iso(), since=since if since is not None else _read_cursor())
    if not peek and since is None and view.next:
        _write_cursor(view.next)
    ready = _approved_ready_tasks()
    memory = pending_memory()
    if json_out:
        _contract.emit_json(_json_view(view, ready, memory))
        return
    ui.header("inbox")
    stored = escalation_views() if view.failed else []
    sections: list[tuple[str, list[tuple[TaskView | EscalationView, bool]]]] = [
        (
            "Needs you",
            [(i, False) for i in view.needs_you] + [(t, True) for t in ready],
        ),
        ("Failed", [(i, False) for i in view.failed]),
        ("Running", [(i, False) for i in view.running]),
        ("Done", [(i, False) for i in view.done_since]),
    ]
    if not memory and not view.decided and not any(items for _, items in sections):
        ui.console.print()
        ui.dim("Nothing needs you.")
        return
    for title, items in sections:
        decided = view.decided if title == "Done" else []
        if items or decided or (memory and title == "Needs you"):
            ui.section(title)
            for item, is_ready in items:
                _render_item(item, ready=is_ready, escalations=view.escalations, stored=stored)
            for decision in decided:
                _render_decided(decision)
            if title == "Needs you":
                for entry in memory:
                    _render_memory(entry)
