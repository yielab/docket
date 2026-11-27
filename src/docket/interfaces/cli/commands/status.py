"""The status command: where a pod stands, or every pod with --all."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import typer
from rich.markup import escape

from docket.agent.ports import UsageDay
from docket.governance import policy as _policy
from docket.governance import quota as _quota
from docket.governance import review as _reviewed
from docket.hops.application import report as _pod_report
from docket.hops.application.usage import aggregate_usage, last_activity, usage_history
from docket.hops.gates import profile as _profile
from docket.interfaces.cli.commands import contract as _contract
from docket.interfaces.cli.commands import notices as _notices
from docket.interfaces.cli.commands import service as _service
from docket.interfaces.cli.commands.setup_sandbox import _off_label, sandbox_state
from docket.interfaces.cli.commands.target import pod_option
from docket.interfaces.cli.render import text, ui
from docket.kernel import clock as _clock
from docket.kernel.home import current_home
from docket.models.application.endpoint import resolve_profile
from docket.observability import trace as _trace
from docket.platform import read_json
from docket.tasks.application import runs as _runs
from docket.tasks.application.actions import approved_ready
from docket.tasks.application.repository import TaskRepository
from docket.teams import fleet as _fleet
from docket.teams import network_posture as _np
from docket.teams import pod as _pod
from docket.teams import pod_settings as _pod_settings
from docket.teams.apply import review as _review
from docket.teams.fleet import project_ids
from docket.teams.models import AgentMeta
from docket.teams.settings import pod_budget

# The filesystem root as cwd: a pod's path prints in its home form, never as "." or "./x".
_ROOT = Path("/")


def pod_ids() -> list[str]:
    """Return registered pod ids once each, excluding flat non-pod agents."""
    projects: set[str] = set()
    for agent in _fleet.list_agents():
        raw = read_json(current_home().meta_path(agent.id))
        project = str(raw.get("pod", "")) or (_pod.pod_of(agent.id) or "")
        if project:
            projects.add(project)
    return sorted(projects)


def _last_activity_or_never(agent_id: str) -> str:
    """``last_activity`` with the ``never`` sentinel the HTTP status route also emits."""
    val = last_activity(agent_id)
    return "never" if val == "—" else val


def _start_running() -> bool:
    """True when ``docket start`` is running (the service's own pid-file check)."""

    return _service.is_running()


def _isolation_phrase() -> str:
    """The sandbox posture in one phrase, from the reader `setup sandbox status` uses."""
    state = sandbox_state()
    backend = str(state["backend"])
    isolation_on = state["isolation"] == "on"
    network = _np.network_posture(
        str(state["network"]), "", jailed=isolation_on and backend != "none"
    ).short
    if isolation_on:
        return f"on ({backend}, network {network})"
    found = "no backend found" if backend == "none" else f"{backend} found"
    return f"{_off_label(str(state['isolation']))}; {found}, network {network}"


def _usage(member_ids: list[str]) -> dict[str, Any]:
    tokens_in = tokens_out = 0
    for mid in member_ids:
        totals = aggregate_usage(mid)
        tokens_in += totals.input_tokens
        tokens_out += totals.output_tokens
    return {"input": tokens_in, "output": tokens_out}


def _last_run(project: str) -> dict[str, Any] | None:
    runs = _runs.list_runs(project)
    if not runs:
        return None
    run = runs[0]
    return {
        "id": str(run.get("id", "")),
        "state": str(run.get("state", "")),
        "finishedAt": run.get("finishedAt"),
    }


def _commands(root: str, project: str) -> dict[str, Any] | None:
    """The commands the operator allowed for the repository at *root* and how many of its
    ``.docket/`` run items now differ; None when nothing was ever allowed."""

    found = _reviewed.lookup(Path(root), project) if root else None
    if found is None:
        return None
    directory = _review.repo_config_dir(Path(root), project)
    changed = len(_review.runs_changed(project, directory)) if directory.is_dir() else 0
    return {"allowed": len(found.items), "date": found.date, "code": found.code, "changed": changed}


def _project_summary(project: str) -> dict[str, Any]:
    registered = {agent.id for agent in _fleet.list_agents()}
    members = _pod.members_of(sorted(registered), project)
    member_rows: list[dict[str, str]] = []
    roots: list[str] = []
    degraded = False

    for member_id, role, _index in members:
        raw = read_json(current_home().meta_path(member_id))
        root = str(raw.get("workDir") or raw.get("codebase") or "")
        if root:
            roots.append(root)
        workspace = current_home().workspace_dir(member_id)
        healthy = workspace.is_dir() and (workspace / current_home().meta_file).is_file()
        degraded = degraded or not healthy
        model = str(raw.get("model") or current_home().default_model)
        member_rows.append(
            {
                "id": member_id,
                "role": role,
                "status": "ready" if healthy else "missing",
                "modelProfile": resolve_profile(model).name,
            }
        )

    queue = _pod_report.task_counts(project)
    if degraded or not members:
        state = "degraded"
    elif queue["waitingApproval"] or queue["waitingInput"]:
        state = "waiting"
    elif queue["running"]:
        state = "active"
    elif queue["failed"]:
        state = "attention"
    else:
        state = "ready"
    lead = _pod.member_id(project, "lead")

    outcomes = _trace.terminal_outcomes(project, window=current_home().metrics_window)
    return {
        "id": project,
        "path": roots[0] if roots else "",
        "status": state,
        "paused": AgentMeta.coerce_paused(_fleet.meta_get(lead, "paused", "")),
        "pausedReason": str(_fleet.meta_get(lead, "pausedReason", "") or ""),
        "memberCount": len(member_rows),
        "isolation": _isolation_phrase(),
        "members": member_rows,
        "tasks": {
            **queue,
            "approvedReady": sum(
                1 for record in TaskRepository.for_pod(project).list() if approved_ready(record)
            ),
        },
        "usage": _usage([m["id"] for m in member_rows]),
        "outcomes": {
            "success": outcomes.success,
            "failure": outcomes.failure,
            "aborted": outcomes.aborted,
            "meanMs": outcomes.mean_ms,
            "p95Ms": outcomes.p95_ms,
        },
        "lastRun": _last_run(project),
        **({"commands": c} if (c := _commands(roots[0] if roots else "", project)) else {}),
        **(
            {"profile": _profile.as_json(_pod_report.project_violations(project))}
            if _profile.effective_profile(project) == _profile.LIGHTS_OUT
            else {}
        ),
        **(
            {"quotas": rows}
            if (rows := _quota.quota_rows(project, _policy.limits_for(None, project)))
            else {}
        ),
        **(
            {"networkGrant": _pod_settings.NETWORK_GRANT_REACH}
            if _pod_settings.network_grant_pods([project])
            else {}
        ),
    }


def _inventory() -> dict[str, Any]:
    """The fleet inventory ``status --all --json`` adds beside the per-pod rows."""
    fleet_state = _fleet.load_fleet()
    registered = {a.id for a in _fleet.list_agents(fleet_state)}
    agents: list[dict[str, Any]] = []
    for pid in project_ids():
        raw = read_json(current_home().meta_path(pid))
        agents.append(
            {
                "id": pid,
                "name": str(raw.get("name", pid)),
                "kind": "project",
                "model": str(raw.get("model", current_home().default_model)),
                "registered": pid in registered,
                "bindings": [
                    {"channel": b.channel, "peerId": b.peer_id}
                    for b in fleet_state.bindings
                    if b.agent_id == pid
                ],
                "lastActivity": _last_activity_or_never(pid),
            }
        )
    return {
        "timestamp": _clock.stamp(),
        "channels": _fleet.channel_names(fleet_state),
        "agents": agents,
    }


def usage_snapshot() -> dict[str, Any]:
    """Per-agent measured token usage, as a bare dict."""
    rows = []
    for pid in project_ids():
        raw = read_json(current_home().meta_path(pid))
        totals = aggregate_usage(pid)
        budget = raw.get("budgetTokens")
        rows.append(
            {
                "id": pid,
                "model": str(raw.get("model", current_home().default_model)),
                "input": totals.input_tokens,
                "output": totals.output_tokens,
                "turns": totals.turns,
                "budgetTokens": int(budget) if budget else None,
            }
        )
    return {"agents": rows}


def _profile_rows(profile: dict[str, Any] | None) -> list[tuple[str, str]]:
    """The ``profile`` row under ``lights-out`` and one indented fix per unmet requirement."""
    if not profile:
        return []
    violations = profile["violations"]
    rows = [("profile", "lights-out, all requirements met" if not violations else "lights-out")]
    rows.extend(("", escape(f"{v['requirement']}: {v['fix']}")) for v in violations)
    return rows


def _command_rows(commands: dict[str, Any] | None) -> list[tuple[str, str]]:
    if not commands:
        return []
    rows = [
        (
            "commands",
            f"{commands['allowed']} allowed on {commands['date']} (code {commands['code']})",
        )
    ]
    if commands["changed"]:
        rows.append(
            (
                "",
                f"{commands['changed']} changed in the repository, waiting for your OK: "
                f"{ui.styled('accent', 'docket run asks')}",
            )
        )
    return rows


def _profiles_text(members: list[dict[str, str]]) -> str:
    """The one profile every member shares, else each role beside its own."""
    names = {member["modelProfile"] for member in members}
    if len(names) == 1:
        return names.pop()
    return f" {ui.sep()} ".join(f"{m['role']} {m['modelProfile']}" for m in members)


def _task_words(tasks: dict[str, Any]) -> str:
    """The non-zero task counts, ``none queued`` when every one is zero; a failed count reads in
    ``error`` and a waiting count in ``warn``."""
    ready = tasks["approvedReady"]
    pending = f"{tasks['pending']} pending" if tasks["pending"] else ""
    if ready:
        pending = f"{pending} ({ready} approved, ready)" if pending else f"{ready} approved, ready"
    parts = [
        pending,
        *(
            _count_words(tasks[key], label, role)
            for key, label, role in (
                ("running", "running", ""),
                ("waitingApproval", "waiting approval", "warn"),
                ("waitingInput", "waiting input", "warn"),
                ("failed", "failed", "error"),
            )
            if tasks[key]
        ),
    ]
    return f" {ui.sep()} ".join(p for p in parts if p) or "none queued"


def _count_words(count: int, label: str, role: str) -> str:
    words = f"{count} {label}"
    return ui.styled(role, words) if role else words


def _budget_words(project: str) -> str:
    """``<bar> 41% · 20.9k of 50k`` for the pod's cap and the tokens counted against it over its
    window; empty when the pod has no cap."""
    cap = pod_budget(project)
    if cap is None:
        return ""
    budget = _pod_report.pod_summary(project)["budget"]
    spent = int(budget["used"])
    window = {"day": " today", "week": " this week"}.get(str(budget["window"]), "")
    bar = ui.bar(spent / cap)
    return f"{bar} {int(spent / cap * 100)}% {ui.sep()} {text.tokens(spent)} of {text.tokens(cap)}{window}"


def _finished_words(outcomes: dict[str, Any]) -> str:
    """``1 done · 1 failed · mean 3m 32s, p95 6m 33s``; ``none yet`` before any task ended."""
    parts = [
        f"{outcomes[key]} {label}"
        for key, label in (("success", "done"), ("failure", "failed"), ("aborted", "aborted"))
        if outcomes[key]
    ]
    if not parts:
        return "none yet"
    if outcomes["meanMs"] is not None and outcomes["p95Ms"] is not None:
        mean = text.duration(outcomes["meanMs"] / 1000)
        p95 = text.duration(outcomes["p95Ms"] / 1000)
        parts.append(f"mean {mean}, p95 {p95}")
    return f" {ui.sep()} ".join(parts)


def _last_run_words(run: dict[str, Any] | None) -> str:
    if not run:
        return "none"
    outcome = {"failed": "error", "succeeded": "success"}.get(run["state"])
    words = ui.styled(outcome, run["state"]) if outcome else escape(run["state"])
    line = f"{ui.styled('accent', text.short(run['id']))} {words}"
    if run.get("finishedAt"):
        line += f" {ui.sep()} {text.clock(str(run['finishedAt']))}"
    return line


def _service_words(running: bool) -> str:
    if not running:
        return f"off {ui.sep()} {ui.styled('accent', 'docket start')}"
    port = _service.running_port()
    return f"running on :{port}" if port else "running"


def _sandbox_words(phrase: str) -> str:
    """``on (landlock, network none)``, or ``off`` in ``error``."""
    return escape(phrase) if phrase.startswith("on (") else ui.styled("error", "off")


def _render_current(summary: dict[str, Any]) -> None:
    usage = summary["usage"]
    members = summary["members"]
    roles = ", ".join(member["role"] for member in members)
    tokens = (
        f"{text.tokens(usage['input'])} in {ui.sep()} {text.tokens(usage['output'])} out"
        if usage["input"] or usage["output"]
        else "none yet"
    )
    member_text = str(summary["memberCount"]) + (f" ({roles})" if roles else "")
    budget = _budget_words(summary["id"])
    rows = [
        ("path", escape(text.path(summary["path"], cwd=_ROOT)) if summary["path"] else ""),
        ("status", summary["status"]),
        *(
            [
                (
                    "paused",
                    f"{summary['pausedReason'] or 'yes'} {ui.sep()} "
                    f"{ui.styled('accent', 'docket run --resume')} clears it",
                )
            ]
            if summary["paused"]
            else []
        ),
        ("members", escape(member_text)),
        *([("models", escape(_profiles_text(members)))] if members else []),
        ("tasks", _task_words(summary["tasks"])),
        *_command_rows(summary.get("commands")),
        *_profile_rows(summary.get("profile")),
        *(
            [("network", escape(f"open by the operator's grant: {summary['networkGrant']}"))]
            if summary.get("networkGrant")
            else []
        ),
        *(
            [
                (
                    "sends",
                    f" {ui.sep()} ".join(escape(_quota.row_text(row)) for row in summary["quotas"]),
                )
            ]
            if summary.get("quotas")
            else []
        ),
        ("tokens", tokens),
        *([("budget", budget)] if budget else []),
        ("finished", _finished_words(summary["outcomes"])),
        ("last run", _last_run_words(summary["lastRun"])),
        ("sandbox", _sandbox_words(summary["isolation"])),
        ("service", _service_words(summary["running"])),
    ]
    ui.header("pod", summary["id"])
    ui.console.print()
    ui.fields(rows)
    ui.attention(_standing([summary["tasks"]]))


def _standing(task_counts: list[dict[str, Any]]) -> list[ui.Notice]:
    """The standing notices that hold: no endpoint, sandbox off, and nothing notifying you only
    while some task failed or waits."""
    needs_you = any(
        counts[key]
        for counts in task_counts
        for key in ("failed", "waitingApproval", "waitingInput")
    )
    found = [_notices.no_endpoint(), _notices.sandbox_off()]
    if needs_you:
        found.append(_notices.console_only())
    return [notice for notice in found if notice is not None]


def _render_all(summaries: list[dict[str, Any]]) -> None:
    ui.header("pods")
    ui.console.print()
    if not summaries:
        ui.warn("No initialized projects. Run docket init inside a project directory.")
    else:
        ui.table(
            [
                [
                    escape(s["id"]),
                    s["status"],
                    str(s["memberCount"]),
                    _task_words(s["tasks"]),
                    escape(text.path(s["path"], cwd=_ROOT)) if s["path"] else ui.unset(),
                ]
                for s in summaries
            ],
            ["POD", "STATUS", "MEMBERS", "TASKS", "PATH"],
            width=ui.console.width,
        )
    ui.attention(_standing([s["tasks"] for s in summaries]))


def _history(pods: list[str], days: int, json_out: bool) -> None:
    merged: dict[str, UsageDay] = {}
    registered = [a.id for a in _fleet.list_agents()]
    for pod_id in pods:
        for member_id, _role, _idx in _pod.members_of(registered, pod_id):
            for rec in usage_history(member_id):
                old = merged.get(rec.date)
                merged[rec.date] = (
                    rec
                    if old is None
                    else UsageDay(
                        date=rec.date,
                        turns=old.turns + rec.turns,
                        input_tokens=old.input_tokens + rec.input_tokens,
                        output_tokens=old.output_tokens + rec.output_tokens,
                    )
                )
    ordered = sorted(merged.values(), key=lambda r: r.date)
    if days > 0:
        ordered = ordered[-days:]
    if json_out:
        _contract.emit_json(
            {
                "history": [
                    {
                        "date": r.date,
                        "turns": r.turns,
                        "input": r.input_tokens,
                        "output": r.output_tokens,
                    }
                    for r in ordered
                ]
            }
        )
        return
    if not ordered:
        ui.note("No dated session data yet")
        return
    ui.table(
        [
            [r.date, str(r.turns), text.tokens(r.input_tokens), text.tokens(r.output_tokens)]
            for r in ordered
        ],
        ["DATE", "TURNS", "INPUT", "OUTPUT"],
    )
    trend = ui.spark([r.input_tokens for r in ordered]) if len(ordered) >= 2 else ""
    if trend:
        ui.console.print()
        ui.fields([("trend", trend)])


def cmd_status(
    all_projects: bool = typer.Option(False, "--all", help="Show every pod"),
    json_out: bool = typer.Option(False, "--json", help="Emit JSON"),
    history: bool = typer.Option(False, "--history", help="Show tokens per day"),
    days: int = typer.Option(0, "--days", min=0, help="With --history, only the last N days"),
    pod: str | None = pod_option(),
) -> None:
    """Show where a pod stands: tasks, tokens, outcomes and the last run; every pod with --all.

    Tokens are measured; docket reports no dollar figure.
    --all --json also carries the fleet inventory (agents, channels).

    Example: docket status --all
    """
    pods = pod_ids()
    if all_projects:
        if history:
            _history(pods, days, json_out)
            return
        summaries = [dict(_project_summary(p), running=_start_running()) for p in pods]
        if json_out:
            _contract.emit_json({"projects": summaries, **_inventory()})
        else:
            _render_all(summaries)
        return
    project = _contract.require_pod(pod)
    if history:
        _history([project], days, json_out)
        return
    summary = dict(_project_summary(project), running=_start_running())
    if json_out:
        _contract.emit_json(summary)
    else:
        _render_current(summary)
