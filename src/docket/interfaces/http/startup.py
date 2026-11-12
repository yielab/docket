"""The one line a service names before it runs: the pending tasks and the routines already due."""

from __future__ import annotations

import datetime as _dt
from collections.abc import Mapping

from docket.kernel import clock as _clock
from docket.tasks.application import queue as _queue
from docket.tasks.application import routines as _routines
from docket.tasks.application.repository import TaskRepository
from docket.tasks.domain.state import Status


def _noun(count: int, singular: str, plural: str) -> str:
    return f"{count} {singular if count == 1 else plural}"


def will_run_line(pending: Mapping[str, int], due: Mapping[str, int]) -> str | None:
    """``will run 3 pending tasks in app-dev; 1 routine due in app-dev``: the tasks of each pod,
    then the routines of each; None when there are none."""
    parts = [
        f"{_noun(n, 'pending task', 'pending tasks')} in {pod}" for pod, n in pending.items() if n
    ]
    due_parts = [f"{_noun(n, 'routine', 'routines')} due in {pod}" for pod, n in due.items() if n]
    clauses = [", ".join(group) for group in (parts, due_parts) if group]
    return f"will run {'; '.join(clauses)}" if clauses else None


def will_run() -> str | None:
    """What the service is about to run, read from the pod queues and the routines without
    changing any of them; None when there is nothing, or when it could not be read."""
    try:
        moment = _dt.datetime.fromtimestamp(_clock.epoch(), tz=_dt.UTC)
        pending: dict[str, int] = {}
        due: dict[str, int] = {}
        for pod in _queue.dispatchable_pods():
            pending[pod] = sum(
                1 for task in TaskRepository.for_pod(pod).list() if task.status == Status.pending
            )
            routines, _problems = _routines.load_routines(pod)
            due[pod] = sum(1 for r in routines if r.enabled and _routines.is_due(pod, r, moment))
        return will_run_line(pending, due)
    except Exception:
        return None
