from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from rich.markup import escape

from docket.governance.approval import approval_call
from docket.hops.application import interruptions as _interruptions
from docket.hops.application import report as _report
from docket.interfaces.cli.commands import task_trace_render as _tr
from docket.interfaces.cli.render import text, ui
from docket.interfaces.cli.render.escalation import answer_command, decision_line, options_line
from docket.kernel import text as _text
from docket.kernel.home import current_home
from docket.kernel.operator_contract import EscalationView
from docket.kernel.ports import git as _git
from docket.observability import trace as _trace
from docket.operator import escalation_views, render_escalation
from docket.tasks.application import evidence as _evidence
from docket.tasks.application import runs as _runs
from docket.tasks.domain.refs import TaskRef
from docket.tasks.domain.state import Status
from docket.tasks.domain.task import TaskRecord
from docket.teams import fleet as _fleet
from docket.teams import pod as _pod
from docket.teams import pod_settings as _pod_settings

_FULL_ID = re.compile(r"\b[a-z][a-z0-9-]*?-[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}\b")
_RUN_PREFIX = re.compile(r"^\d+ returned task\(s\) failed: \S+: ")
# Kinds that ask for a yes or a no, as opposed to a question.
_APPROVAL_LIKE = ("approval", "gate", "check_changed")
_LISTED_UNANSWERED = 3
# A task still ahead of its last ask: the forecast describes a future only these have.
_FORECAST_STATUSES = frozenset(
    {Status.pending, Status.running, Status.waiting_input, Status.waiting_approval}
)
_FORECAST_LINES = 3


def _say(line: str) -> None:
    ui.console.print(line, markup=False, emoji=False)


def _shorten(line: str) -> str:
    """*line* with every full task or run id in it cut to its short form."""
    return _FULL_ID.sub(lambda m: text.short(m.group(0)), line)


def status_cell(status: str) -> str:
    """A status as a table cell or field value: green when done, red when failed."""
    role = {"done": "success", "failed": "error"}.get(status)
    return ui.styled(role, status) if role else escape(status)


def _pod_codebase(project: str) -> str:
    return str(_fleet.meta_get(_pod.member_id(project, "implementer"), "codebase", "") or "")


def _worktree(project: str, record: TaskRecord) -> dict[str, str] | None:
    """The task's worktree record when it has a directory that was not pruned."""
    wt = record.worktree
    path = record.worktree_dir
    if wt is None or not path:
        return None
    codebase = _pod_codebase(project)
    root = f"git -C {codebase} " if codebase else "git "
    git_dir, common_dir = wt.git_dir or "", wt.common_dir or ""
    _git.trust_worktree(path, git_dir, common_dir)
    where = (
        f"GIT_DIR={git_dir} GIT_COMMON_DIR={common_dir} GIT_WORK_TREE={path} git"
        if git_dir and common_dir
        else f"git -C {path}"
    )
    return {
        "path": path,
        "branch": wt.branch,
        "baseCommit": wt.base_commit,
        "diff": f"{where} diff {wt.base_commit}",
        "merge": f"{root}merge {wt.branch}",
    }


def _list_item(project: str, record: TaskRecord) -> dict[str, Any]:
    wt = _worktree(project, record)
    return {
        "id": record.id,
        "priority": record.priority,
        "status": str(record.status),
        "description": record.description,
        "worktree": wt["path"] if wt else None,
    }


def _hop_rows(ev: _evidence.TaskEvidence) -> list[list[str]]:
    return [
        [
            hop.step_id,
            hop.role,
            "yes" if hop.ok else "no",
            hop.verdict or "-",
            str(hop.verify.exit_code) if hop.verify else "-",
            hop.commit[:8] if hop.commit else "-",
            text.tokens(hop.usage.input) if hop.usage else "-",
            text.tokens(hop.usage.output) if hop.usage else "-",
        ]
        for hop in ev.hops
    ]


def _source_rows(ev: _evidence.TaskEvidence) -> list[tuple[str, str]]:
    """The one line a folder task adds under its hops: the addresses its hops read and the cited
    ones nobody read. Nothing for a task with neither."""
    read, unread = ev.sources or [], ev.unread_citations or []
    if not read and not unread:
        return []
    parts = []
    if read:
        stored = sum(1 for s in read if s.stored)
        parts.append(f"{text.count(len(read), 'address', 'addresses')} read ({stored} stored)")
    if unread:
        cited = text.count(len(unread), "cited address", "cited addresses")
        parts.append(f"{cited} nobody read: {', '.join(escape(u) for u in unread)}")
    return [("sources", "; ".join(parts))]


def _run_rows(run_ids: tuple[str, ...], *, failed_task: bool = False) -> list[tuple[str, str]]:
    """One row per run: its short id, then its state, when it was created and how it ended.
    A failed task's rows leave the error out: the ``why`` field above them words it."""
    rows = []
    for run_id in run_ids:
        rec = _runs.get_run(run_id) or {}
        parts = [str(rec.get("state", "?"))]
        if rec.get("created"):
            parts.append(text.clock(str(rec["created"])))
        cancel = rec.get("cancellation")
        if isinstance(cancel, dict) and cancel.get("requestedAt"):
            stopped = text.clock(str(cancel["stoppedAt"])) if cancel.get("stoppedAt") else "not yet"
            requested = text.clock(str(cancel["requestedAt"]))
            parts.append(f"cancel requested {requested}, stopped {stopped}")
        if rec.get("error") and not failed_task:
            parts.append(_shorten(_RUN_PREFIX.sub("", str(rec["error"]))))
        rows.append((text.short(run_id), escape("  ".join(parts))))
    return rows


def _approval_expiry_hours(project: str) -> int:
    try:
        return _pod_settings.PodSettings.load_for(project).approval_expiry_hours
    except _pod_settings.PodSettingsError:
        return 24


def mode_line(project: str, mode: str) -> str:
    """What the resolved approval mode means for a call that needs a person."""
    if mode == "wait":
        wait = text.duration(current_home().tool_approval_timeout)
        return f"A run waits {wait} for your answer to an approval, then denies the call"
    if mode == "park":
        hours = _approval_expiry_hours(project)
        return (
            f"The task parks until you answer; an approval left unanswered expires after {hours}h"
        )
    return "Approvals are refused at once; nothing waits for you"


def _render_forecast(project: str, task_id: str) -> None:
    """What may stop the task for a person, in at most three lines, then where the rest is."""
    items = _interruptions.forecast(project, caller_default=_report.caller_default())
    askers = [f"  - {i.description}" for i in items if i.kind in _interruptions.ASK_KINDS]
    mode = next((i for i in items if i.kind == "mode"), None)
    room = _FORECAST_LINES - (mode is not None)
    if not askers:
        askers = [f"  {_interruptions.NOTHING_WILL_ASK}"]
    elif len(askers) > room:
        left = len(askers) - room + 1
        listed = text.short(task_id)
        askers = [*askers[: room - 1], f"  and {left} more: docket task show {listed} --json"]
    for line in askers:
        _say(line)
    if mode is not None:
        ui.dim(escape(f"  {mode_line(project, mode.detail)}"))
    classes = ui.styled("accent", "docket setup sandbox classes")
    channels = ui.styled("accent", "docket setup notify list")
    ui.note(f"always asked: {classes} {ui.sep()} who is notified: {channels}")


def _waiting_on(found: TaskRef) -> list[EscalationView]:
    """The escalations the task is waiting on a person for."""
    views = escalation_views(pod=found.project, task=found.task_id)
    return [v for v in views if v.state == "pending"]


def _decided_for(found: TaskRef) -> list[EscalationView]:
    """The escalations the pod settled for the task without a person."""
    views = escalation_views(pod=found.project, task=found.task_id)
    return [v for v in views if v.state == "decided"]


def _decision_lines(view: EscalationView) -> list[str]:
    """What to print under one pending escalation: its options and the commands that answer it."""
    rendered = render_escalation(view, "full")
    if view.kind in ("consult", "input"):
        listed = options_line(rendered.options)
        return ([f"    options: {listed}"] if listed else []) + [
            f"    answer:  {answer_command(text.short(view.task), rendered.options)}"
        ]
    return [
        f"    approve: docket task answer {view.id} --option approve_once",
        f"    deny:    docket task answer {view.id} --option deny",
    ]


def _render_waiting(found: TaskRef) -> None:
    views = _waiting_on(found)
    if not views:
        return
    ui.section("Waiting on you")
    for view in views:
        rendered = render_escalation(view, "full")
        prompt = (rendered.prompt or "").replace("\n", "\n    ")
        _say(f"  {rendered.title}: {prompt}")
        for line in _decision_lines(view):
            _say(line)


def _render_outward(found: TaskRef) -> None:
    """The whole call of each pending outward approval: what a person is asked to let leave."""
    shown = [(v.id, approval_call(v.id)) for v in _waiting_on(found) if v.outward]
    calls = [(esc_id, call) for esc_id, call in shown if call is not None]
    if not calls:
        return
    ui.section("What leaves")
    for esc_id, call in calls:
        _say(f"  {esc_id}:")
        _say("    " + call.replace("\n", "\n    "))


def _render_unused(found: TaskRef) -> None:
    """One line per approved call a hop ended without issuing again."""
    events = [
        r["payload"]
        for r in _trace.read_trace(_trace_file(found))
        if r.get("event_type") == "approval_unused" and isinstance(r.get("payload"), dict)
    ]
    if not events:
        return
    ui.section("Approved, not used")
    for payload in events:
        _say(
            f"  {payload.get('role', '')} was told to issue the approved {payload.get('tool', '')} "
            f"call again and did not ({payload.get('escalation', '')})"
        )


def _render_decided(found: TaskRef) -> None:
    views = _decided_for(found)
    if not views:
        return
    ui.section("Decided without you")
    for view in views:
        rendered = render_escalation(view, "full")
        prompt = (rendered.prompt or "").replace("\n", "\n    ")
        _say(f"  {rendered.title}: {prompt}")
        _say(f"    {decision_line(view)}")


def asked_what(view: EscalationView, calls: Mapping[str, str] | None = None) -> str:
    """What one escalation asked, on one line cut at 80 characters: the call an approval paused
    (found by its call id in *calls*, else read off the prompt), else the prompt itself."""
    call = (calls or {}).get(view.caused_by) or _tr.prompt_call(view.prompt)
    return call or _text.ellipsize(_text.one_line(view.prompt), _tr.ARG_MAX)


def ended_as(view: EscalationView) -> str:
    """How one escalation ended, as a person reads it."""
    if view.state == "pending":
        return "still waiting"
    if view.state == "expired":
        return "expired"
    if view.state == "decided":
        return f"decided by {view.policy}"
    resolution = view.resolution
    option = resolution.option_id if resolution and resolution.option_id else ""
    if resolution is None:
        return "closed unanswered"
    return {
        "approve_once": "approved once",
        "approve_task": "approved for the task",
        "deny": "denied",
    }.get(option, f"answered ({option})" if option else "answered")


def unanswered(view: EscalationView) -> bool:
    """Whether a person never answered *view*: it expired, still waits, or closed with its task."""
    return view.kind in _APPROVAL_LIKE and ended_as(view) in (
        "expired",
        "still waiting",
        "closed unanswered",
    )


_WALL_CLOCK = re.compile(
    r"exceeded wall_clock_timeout_s=([\d.]+)(?: \(source: [^;)]*; raise (\w+)\))?"
)


def _limit_words(reason: str) -> str:
    """A turn's time limit said as a sentence; any other *reason* unchanged."""
    limit = _WALL_CLOCK.search(reason)
    if limit is None:
        return reason
    setting = limit.group(2) or "turnTimeoutS"
    return f"the turn ran out of time ({float(limit.group(1)):g}s, {setting})"


def failure_reason(
    reason: str,
    views: Sequence[EscalationView],
    calls: Mapping[str, str] | None = None,
    *,
    brief: bool = False,
) -> str:
    """Why a task failed, for every screen that says it. Approvals nobody answered among *views*
    lead, since the limit that then ended the turn is not the cause; *brief* gives their count
    alone. *calls* maps a call id to what the call was; without it the prompts are read."""
    waited = [asked_what(v, calls) for v in views if unanswered(v)]
    reason = _shorten(reason).strip()
    if not waited:
        return reason
    head = f"{text.count(len(waited), 'approval')} went unanswered"
    then = _limit_words(reason)
    if brief:
        return f"{head}, then {then}" if then else head
    listed = "; ".join(waited[:_LISTED_UNANSWERED])
    more = len(waited) - _LISTED_UNANSWERED
    if more > 0:
        listed += f"; and {more} more"
    return f"{head}: {listed}. Then {then}" if then else f"{head}: {listed}."


def _render_asked(views: Sequence[EscalationView], calls: Mapping[str, str]) -> None:
    """One line per escalation the task raised, oldest first."""
    if not views:
        return
    ui.section("Asked")
    ordered = sorted(views, key=lambda v: (v.asked_at, v.seq))
    ui.fields(
        [
            (
                text.clock(v.asked_at),
                escape(f"{asked_what(v, calls)}  ({ended_as(v)})"),
            )
            for v in ordered
        ]
    )


def _render_worktree(found: TaskRef, wt: dict[str, str]) -> None:
    ui.section("Worktree")
    ui.fields(
        [
            ("path", escape(text.path(wt["path"]))),
            ("branch", escape(wt["branch"])),
            ("base", escape(wt["baseCommit"][:8])),
            ("diff", ui.styled("accent", f"docket task diff {text.short(found.task_id)}")),
            ("merge", ui.styled("accent", f"git merge {wt['branch']}")),
        ]
    )


def _render_show(
    found: TaskRef,
    record: TaskRecord,
    ev: _evidence.TaskEvidence,
    wt: dict[str, str] | None,
    notes: list[dict[str, Any]],
) -> None:
    views = escalation_views(pod=found.project, task=found.task_id)
    calls = _tr.call_targets(_trace.read_trace(_trace_file(found)))
    ui.header("task", text.short(found.task_id))
    rows: list[tuple[str, str]] = []
    why = failure_reason(record.reason, views, calls) if str(record.status) == "failed" else ""
    if why:
        rows.append(("why", escape(why)))
    rows += [
        ("pod", ui.styled("accent", found.project)),
        ("id", ui.styled("accent", found.task_id)),
        ("status", status_cell(str(record.status))),
        ("priority", escape(str(record.priority))),
        ("task", escape(record.description)),
    ]
    ui.fields(rows)
    _render_asked(views, calls)
    if ev.hops:
        ui.section("Hops")
        cols = ["HOP", "ROLE", "OK", "VERDICT", "VERIFY", "COMMIT", "TOKENS IN", "TOKENS OUT"]
        ui.table([[escape(c) for c in row] for row in _hop_rows(ev)], cols)
    if source_rows := _source_rows(ev):
        ui.fields(source_rows)
    if found.run_ids:
        ui.section("Runs")
        ui.fields(_run_rows(found.run_ids, failed_task=str(record.status) == "failed"))
    if wt is not None:
        _render_worktree(found, wt)
    _render_waiting(found)
    _render_outward(found)
    _render_unused(found)
    _render_decided(found)
    if notes:
        ui.section("Corrections")
        for rec in notes:
            _say(
                f"  {text.clock(str(rec.get('ts', '')))}  {rec.get('kind', '')}  {rec.get('text', '')}"
            )
    if str(record.status) in _FORECAST_STATUSES:
        ui.section("May ask you")
        _render_forecast(found.project, found.task_id)


def _show_json(
    found: TaskRef,
    record: TaskRecord,
    ev: _evidence.TaskEvidence,
    wt: dict[str, str] | None,
    notes: list[dict[str, Any]],
) -> dict[str, Any]:
    forecast = _interruptions.forecast(found.project, caller_default=_report.caller_default())
    decided = [v.model_dump(by_alias=True, mode="json") for v in _decided_for(found)]
    return {
        "pod": found.project,
        "task": {**_list_item(found.project, record), "worktree": wt},
        "evidence": json.loads(ev.model_dump_json(by_alias=True)),
        "runs": [_runs.get_run(r) for r in found.run_ids],
        "corrections": notes,
        "interruptions": [
            {"kind": i.kind, "description": i.description, "detail": i.detail} for i in forecast
        ],
        "escalations": [v.model_dump(by_alias=True, mode="json") for v in _waiting_on(found)],
        **({"decided": decided} if decided else {}),
    }


def _trace_file(found: TaskRef) -> Path:
    return _tr.trace_file(found.project, found.task_id)
