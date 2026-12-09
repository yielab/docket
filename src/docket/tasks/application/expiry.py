"""The deadline of an escalation: the pod's window, cut short by its task's own."""

from __future__ import annotations

import datetime as _dt
from typing import Literal

from docket.kernel import clock as _clock
from docket.tasks.domain.task import TaskRecord
from docket.teams.settings import load_pod_settings

DeadlineKind = Literal["approval", "question"]


def escalation_deadline(
    pod: str,
    task: TaskRecord | None,
    kind: DeadlineKind,
    *,
    own: str | None = None,
) -> str:
    """The ISO deadline of an escalation of *task* stamped now: the earlier of the pod's window
    for *kind* (or *own*, a deadline the escalation already carries) and the task's
    ``escalationExpiryMinutes``, which never lengthens one."""
    now = _clock.now()
    settings = load_pod_settings(pod)
    hours = settings.approval_expiry_hours if kind == "approval" else settings.input_expiry_hours
    deadline = _clock.parse_iso(own) or now + _dt.timedelta(hours=hours)
    minutes = task.escalation_expiry_minutes if task is not None else None
    if minutes is not None:
        deadline = min(deadline, now + _dt.timedelta(minutes=minutes))
    return deadline.isoformat()
