"""Age-based purge of what a finished task left: its sessions, and, when the operator asks, its record.

Both stores hold a third party's conversation text. A task is purgeable once it is terminal and its
``completedAt`` is older than the window, so a task that is queued, running, waiting or blocked is
never touched, whatever its age. A failed task ``dispatch --resume`` would still claim is kept too,
and so is a task with no readable ``completedAt``. A session whose key names no task (a direct
run, an operator chat) is not attributable and is left alone. ``audit.log`` is never swept.

Sessions follow the trace window (``Home.trace_retention_s``). Records have their own window,
``Home.task_retention_s``, unset by default: a plan of record follows the queue by ``updatedSince``,
so docket never drops a record on its own initiative.
"""

from __future__ import annotations

import contextlib

from docket.agent import session as _session
from docket.kernel import clock as _clock
from docket.kernel.home import current_home
from docket.kernel.ids import parse_step_session_key
from docket.tasks.application import queue as _queue
from docket.tasks.application.repository import TaskRepository
from docket.tasks.application.worktree_prune import prune_task_worktree
from docket.tasks.domain import state as _state
from docket.tasks.domain.task import TaskRecord

__all__ = ["purge_task_records", "purge_task_sessions"]


def _ended_before(task: TaskRecord, cutoff: float) -> bool:
    """Whether *task* is finished for good and its end is older than *cutoff* (an epoch)."""
    if not task.is_terminal:
        return False
    if task.status == _state.Status.failed and task.failure_kind in _state.RESUMABLE_FAILURE_KINDS:
        return False
    ended = _clock.parse_epoch(task.completed_at)
    return ended is not None and ended < cutoff


def _pods(project: str | None) -> list[str]:
    return [project] if project is not None else sorted(_queue.dispatchable_pods())


def purge_task_sessions(
    project: str | None = None,
    *,
    retention_s: int | None = None,
    dry_run: bool = False,
    now: float | None = None,
) -> int:
    """Delete the sessions of terminal tasks that ended before the window (default
    ``Home.trace_retention_s``), of *project* or of every pod. Returns the sessions deleted (or,
    under *dry_run*, that would be)."""
    window = current_home().trace_retention_s if retention_s is None else retention_s
    cutoff = (now if now is not None else _clock.epoch()) - window
    expired = {
        (pod, task.id)
        for pod in _pods(project)
        for task in TaskRepository.for_pod(pod).list()
        if _ended_before(task, cutoff)
    }
    return _delete_sessions(expired, dry_run=dry_run)


def _delete_sessions(tasks: set[tuple[str, str]], *, dry_run: bool) -> int:
    if not tasks:
        return 0
    doomed = [key for key in _session.session_keys() if parse_step_session_key(key) in tasks]
    if not dry_run:
        for key in doomed:
            _session.delete_session(key)
    return len(doomed)


def purge_task_records(
    project: str | None = None,
    *,
    retention_s: int | None = None,
    dry_run: bool = False,
    now: float | None = None,
) -> int:
    """Delete the terminal tasks that ended before the window (default ``Home.task_retention_s``;
    none when that is unset), with their worktrees and sessions, from *project* or from every
    pod. Returns the records deleted (or, under *dry_run*, that would be)."""
    window = current_home().task_retention_s if retention_s is None else retention_s
    if window is None:
        return 0
    cutoff = (now if now is not None else _clock.epoch()) - window
    removed = 0

    def _expired(task: TaskRecord) -> bool:
        return _ended_before(task, cutoff)

    for pod in _pods(project):
        repo = TaskRepository.for_pod(pod)
        if dry_run:
            removed += sum(1 for task in repo.list() if _expired(task))
            continue
        gone = repo.remove_where(_expired)
        for task in gone:
            if task.worktree_dir:
                with contextlib.suppress(Exception):
                    prune_task_worktree(pod, task, force=True, dry_run=False)
        _delete_sessions({(pod, task.id) for task in gone}, dry_run=False)
        removed += len(gone)
    return removed
