"""The run command: drive a pod's pending tasks through its pipeline."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Literal

import typer
from rich.markup import escape

from docket import bootstrap as _bootstrap
from docket.governance import review as _reviewed
from docket.hops.application import report as _report
from docket.hops.application import steps as _steps
from docket.hops.application import sweep as _sweep
from docket.hops.application.usage import aggregate_usage, pod_counted_tokens
from docket.interfaces.cli.commands import contract as _contract
from docket.interfaces.cli.commands import notices as _notices
from docket.interfaces.cli.commands import task_render as _task_render
from docket.interfaces.cli.commands.setup import readiness
from docket.interfaces.cli.commands.target import pod_option
from docket.interfaces.cli.render import progress as _progress
from docket.interfaces.cli.render import text, ui
from docket.interfaces.cli.render.apply import run_item_label
from docket.kernel import clock as _clock
from docket.kernel.errors import CanonicalFormRefused, DispatchError
from docket.operator import escalation_views, flush, load_catalog
from docket.pipeline.domain import plan as _orch
from docket.pipeline.domain import spec as _pipeline
from docket.tasks.application import lifecycle as _lifecycle
from docket.tasks.application import runs as _runs
from docket.tasks.application.repository import TaskRepository, claimable
from docket.tasks.domain.state import Status
from docket.teams import config_docs as _config_docs
from docket.teams import fleet as _fleet
from docket.teams import pod as _pod_core
from docket.teams import roles as _arch
from docket.teams import settings as _settings
from docket.teams.apply import model as _model
from docket.teams.apply import plan as _pod_apply
from docket.teams.apply import review as _review
from docket.teams.apply import write as _write


def _repo_dir(project: str) -> Path | None:
    """The configuration-of-record directory of *project*'s Lead, or None with no codebase."""
    codebase = _fleet.meta_get(_pod_core.member_id(project, "lead"), "codebase", "")
    return _review.repo_config_dir(Path(codebase), project) if codebase else None


def _ask_changed_commands(changes: _pod_apply.RepoChanges) -> bool:
    """Show before/now for each changed command and ask; off a terminal warn and say no."""

    when = f" on {changes.allowed_on}" if changes.allowed_on else ""
    if not _contract.is_tty():
        ui.warn(
            "The repository changed a command that needs your OK. Running with the version "
            f"you allowed{when}. To review it, run docket run on a terminal."
        )
        return False
    ui.console.print(f"The repository changed a command since you allowed it{when}:")
    for change in changes.runs_changed:
        ui.console.print(f"  {escape(run_item_label(change.item))}")
        ui.console.print(f"    before: {escape(change.before or '(not allowed before)')}")
        ui.console.print(f"    now:    {escape(change.item.runs)}")
    if _contract.ask("Allow the new version?", default=False):
        return True
    ui.info(f"Running with the version you allowed{when}.")
    return False


def _pick_up_repository(project: str) -> None:
    """Apply what the pod's repository changed in ``.docket/`` since the last apply; a changed
    command needs the operator's OK, else the pod keeps the version it has."""

    directory = _repo_dir(project)
    if directory is None:
        return
    try:
        changes = _pod_apply.repo_changes(project, directory)
    except _model.PodApplyError as exc:
        ui.warn(f"The repository's .docket/ was not applied: {exc}. Running with the pod as it is.")
        return
    if changes is None:
        return
    if changes.review.refused:
        ui.warn(
            f"The repository lets the agent run {', '.join(changes.review.refused)}, which is "
            "never applied. Running with the pod as it is."
        )
        return
    if changes.runs_changed and not _ask_changed_commands(changes):
        return
    if changes.review.runs and (changes.runs_changed or changes.allowed_on):
        _reviewed.remember(_review.repo_root(directory), project, changes.review.runs)
    _write.apply(changes.plan)
    if changes.adds_changed:
        ui.info(f"Updated from the repository: {', '.join(changes.adds_changed)}.")


def _parse_vars(values: list[str]) -> dict[str, str]:
    """``key=value`` strings as a mapping; a malformed one exits 2 naming it."""
    out: dict[str, str] = {}
    for raw in values:
        key, sep, value = raw.partition("=")
        if not sep or not key.strip():
            ui.error(f"--var {raw!r} is not key=value", "Pass --var key=value")
            raise typer.Exit(2)
        out[key.strip()] = value
    return out


def _load_spec(path: Path, project: str) -> _pipeline.PipelineSpec:
    """Load and validate a pipeline file; a problem exits 1, a canonical step exits 2."""
    try:
        _config_docs.load_document(path, kind="pipeline")
    except _config_docs.ConfigDocError as exc:
        ui.error(f"Pipeline file is invalid: {exc}", f"Check it with docket pod validate {path}")
        raise typer.Exit(2 if isinstance(exc, CanonicalFormRefused) else 1) from exc
    result = _pipeline.load_pipeline(
        path.read_text(encoding="utf-8"), roles=_arch.load_registry(project).names()
    )
    if result.spec is None or result.errors:
        for err in result.errors:
            ui.fail(f"  {err}")
        ui.error("Pipeline file is invalid", f"Check it with docket pod validate {path}")
        raise typer.Exit(1)
    return result.spec


def _plan_flow(plan: _orch.ExecutionPlan) -> str:
    """The runnable steps of *plan* as ``ui.flow`` draws them, a parallel group as ``(a | b)``
    and a role the pod lacks after a dashed arrow."""
    steps: list[str] = []
    for node in plan.runnable_nodes():
        if isinstance(node, _orch.PlannedGroup):
            steps.append(
                "(" + " | ".join(c.role or c.agent or c.step_id for c in node.children) + ")"
            )
        else:
            steps.append(node.role or node.agent or node.step_id)
    missing = [
        node.role or node.step_id
        for node in plan.nodes
        if isinstance(node, _orch.PlannedUnit) and node.skipped
    ]
    return ui.flow(steps, missing=missing)


def _pod_usage(project: str) -> tuple[int, int]:
    """The pod's measured input and output tokens so far."""

    ids = [a.id for a in _fleet.list_agents()]
    tokens_in = tokens_out = 0
    for mid, _role, _idx in _pod_core.members_of(ids, project):
        totals = aggregate_usage(mid)
        tokens_in += totals.input_tokens
        tokens_out += totals.output_tokens
    return tokens_in, tokens_out


def _clear_pause(project: str) -> None:
    """``--resume``: clear the Lead's auto-pause and un-block the pod's blocked tasks."""
    unblocked = _lifecycle.resume_pod(project).unblocked
    if unblocked:
        ui.info(f"Unblocked {unblocked} blocked task(s) in pod '{project}'")


def _flush_notify_after_dispatch() -> None:
    """One notify flush after the tasks' lines, before ``Next:``. Silent unless a delivery
    failed."""

    now = _clock.stamp()
    report = flush(list(load_catalog().entries.values()), _bootstrap.sink_for, now=now)
    if report.error:
        ui.warn(escape(f"notify: {report.error}"))
    if report.failed:
        ui.warn(f"notify: {report.failed} delivery failure(s) — see channels-health.json")


_NEEDS_OPERATOR = ("waiting_approval", "waiting_input", "blocked")


def _failure_reason(res: Any, project: str, short: str) -> str:
    """Why *res* failed, in the words ``task show`` uses and pointing at it when approvals went
    unanswered, since the time limit that then ended the turn is the wrong setting to raise."""
    views = escalation_views(pod=project, task=res.task_id)
    reason = _task_render.failure_reason(str(res.reason), views, brief=True)
    if not any(_task_render.unanswered(view) for view in views):
        return reason
    return f"{reason} {ui.sep()} docket task show {short}"


def _task_window(hops: list[Any]) -> float | None:
    """Seconds from the first hop's start to the last hop's end, or ``None`` when no hop kept both."""
    starts = [t for h in hops if (t := _clock.parse_iso(h.started_at)) is not None]
    ends = [t for h in hops if (t := _clock.parse_iso(h.finished_at)) is not None]
    return (max(ends) - min(starts)).total_seconds() if starts and ends else None


def _render_result(res: Any, project: str) -> None:
    """One line per task; ids and model-written reasons are data, never Rich markup."""
    short = text.short(res.task_id)
    if res.status == "done":
        parts = [short + " done", text.count(len(res.hops), "hop")]
        window = _task_window(res.hops)
        if window is not None:
            parts.append(text.duration(window))
        ui.success(escape(f" {ui.sep()} ".join(parts)))
    elif res.status in _NEEDS_OPERATOR:
        ui.warn(escape(f"{short} {res.status.replace('_', ' ')} {ui.sep()} {res.reason}"))
    else:
        reason = _failure_reason(res, project, short) if res.status == "failed" else res.reason
        ui.fail(escape(f"{short} {res.status} {ui.sep()} {reason}"))
    for hop in res.hops:
        if hop.verification_skipped:
            ui.note(escape(f"no verify command for {hop.member_id}: the gate was skipped"))


def _summary(results: list[Any], tokens_in: int, tokens_out: int) -> bool:
    """The one total line, naming only the counts that are not zero; whether the run leaves a
    task for the operator (failed, waiting or blocked)."""
    done = sum(1 for r in results if r.status == "done")
    waiting = sum(1 for r in results if r.status in ("waiting_approval", "waiting_input"))
    blocked = sum(1 for r in results if r.status == "blocked")
    failed = len(results) - done - waiting - blocked
    counts = [(done, "done"), (failed, "failed"), (waiting, "waiting"), (blocked, "blocked")]
    parts = [f"{n} {word}" for n, word in counts if n] or ["0 done"]
    spent = f"{text.tokens(tokens_in + tokens_out)} tokens"
    if tokens_in + tokens_out:
        spent += f" ({text.tokens(tokens_in)} in {ui.sep()} {text.tokens(tokens_out)} out)"
    parts.append(spent)
    (ui.fail if failed else ui.success)(f" {ui.sep()} ".join(parts))
    return bool(failed or waiting or blocked)


def _pod_dispatch(
    project: str,
    *,
    resume: bool = False,
    timeout: int | None = None,
    progress: bool = False,
    no_prompt: bool = False,
    spec: _pipeline.PipelineSpec | None = None,
    variables: dict[str, str] | None = None,
) -> None:
    """Drive the pod's pending tasks through the pipeline, one real turn per hop.

    Recorded in the run registry (source ``cli``), so a failure shows in ``docket log``."""

    try:
        _pod_core.pod_pipeline(project)
        effective = spec if spec is not None else _steps.effective_pipeline(project, None)
        plan = _orch.resolve_plan(
            effective, _pod_core.pod_full_roster(project), registry=_arch.load_registry(project)
        )
        cap = _settings.pod_budget(project)
    except DispatchError as ex:
        ui.error(str(ex))
        raise typer.Exit(1) from ex
    if resume:
        _clear_pause(project)
    tasks = TaskRepository.for_pod(project).list()
    pending = [t for t in tasks if t.status == Status.pending]
    resumable = [t for t in tasks if t.status == Status.failed and claimable(t, resume=resume)]
    # A crashed dispatcher leaves a task ``running``; dispatch_pod's own stale-claim sweep
    # judges whether its claim is stale, so under --resume a running task is enough to enter.
    running = [t for t in tasks if resume and t.status == Status.running]
    if not pending and not resumable and not running:
        ui.warn(
            f"No pending tasks in pod '{project}'. Queue one: docket task add \"<description>\""
        )
        return
    count = text.count(len(pending), "pending task")
    if resume:
        count += f", {len(resumable)} resumable"
        if running:
            count += f", {len(running)} running (reclaimed only if the claim is stale)"
    ui.dim(f"{ui.mark('start')} {count} {ui.sep()} {_plan_flow(plan)}")
    if cap is not None:
        ui.note(
            f"pod budget: {text.tokens(cap)} tokens, "
            f"{text.tokens(pod_counted_tokens(project))} counted so far"
        )

    record = _runs.create_run("cli", project)
    usage_before = _pod_usage(project)

    def _fn() -> list[Any]:
        default: Literal["wait", "park"] = _report.caller_default()
        return _sweep.dispatch_pod(
            project,
            resume=resume,
            turn_timeout=timeout,
            verify_timeout=timeout,
            spec=spec,
            variables=variables,
            approval_default=default,
        )

    if _progress.should_render(progress_flag=progress):
        results = _progress.dispatch_with_progress(
            record["id"],
            _fn,
            prompt=_progress.should_prompt(no_prompt_flag=no_prompt, render=True),
        )
    else:
        results = _runs.execute(record["id"], _fn)
    if results is None:
        failed_run = _runs.get_run(record["id"])
        error = str(failed_run.get("error", "")) if failed_run else ""
        ui.error(f"Run failed: {error}", f"See docket log for run {record['id']}")
        raise typer.Exit(1)
    for res in results:
        _render_result(res, project)
    after = _pod_usage(project)
    needs_operator = _summary(
        results, max(after[0] - usage_before[0], 0), max(after[1] - usage_before[1], 0)
    )
    _flush_notify_after_dispatch()
    if needs_operator and (notice := _notices.console_only()) is not None:
        ui.attention([notice])
    _contract.next_step("docket inbox" if needs_operator else "docket status")
    final = _runs.get_run(record["id"])
    if final is not None and final.get("state") == "failed":
        raise typer.Exit(1)


def cmd_run(
    resume: bool = typer.Option(
        False, "--resume", help="Reclaim stale claims and clear a budget auto-pause"
    ),
    timeout: int | None = typer.Option(
        None, "--timeout", min=1, help="Agent-turn and verifyCmd timeout in seconds"
    ),
    progress: bool = typer.Option(False, "--progress", help="Show hop progress on stderr"),
    no_prompt: bool = typer.Option(False, "--no-prompt", help="Never ask for approval in place"),
    pipeline: Path | None = typer.Option(
        None,
        "--pipeline",
        exists=True,
        dir_okay=False,
        readable=True,
        help="Run this pipeline file instead of the pod's own",
    ),
    var: list[str] = typer.Option(
        [], "--var", help="Pipeline variable key=value; repeat for several"
    ),
    dry_run: bool = typer.Option(False, "--dry-run", help="Print the plan and start nothing"),
    pod: str | None = pod_option(),
) -> None:
    """Run the pod's pending tasks through its pipeline, one real agent turn per hop.

    Each task is claimed before its first hop and every hop is saved as it finishes, so a
    crash loses at most the hop in flight. --dry-run prints the plan the executor would
    follow and starts nothing; --resume reclaims stale claims and clears a budget pause.

    Example: docket run --dry-run
    """

    project = _contract.require_pod(pod)
    variables = _parse_vars(var)
    spec = _load_spec(pipeline, project) if pipeline is not None else None
    if dry_run:
        _dry_run(project, spec)
        return
    piece = readiness().endpoint
    if not piece.ok:
        ui.error("No model endpoint yet", "Run docket setup")
        raise typer.Exit(1)
    _pick_up_repository(project)
    _pod_dispatch(
        project,
        resume=resume,
        timeout=timeout,
        progress=progress,
        no_prompt=no_prompt,
        spec=spec,
        variables=variables or None,
    )


def _dry_run(project: str, spec: _pipeline.PipelineSpec | None) -> None:
    """Print the plan the executor renders for *project*; nothing is claimed or recorded."""
    try:
        _pod_core.pod_pipeline(project)
        effective = spec if spec is not None else _steps.effective_pipeline(project, None)
        plan = _orch.resolve_plan(
            effective, _pod_core.pod_full_roster(project), registry=_arch.load_registry(project)
        )
    except DispatchError as ex:
        ui.error(str(ex))
        raise typer.Exit(1) from ex
    pending = sum(1 for t in TaskRepository.for_pod(project).list() if t.status == Status.pending)
    ui.header("run plan", project)
    ui.console.print()
    ui.console.print(_orch.render_plan(plan), markup=False)
    ui.console.print()
    ui.note(f"{text.count(pending, 'pending task')} would run; nothing was started")
