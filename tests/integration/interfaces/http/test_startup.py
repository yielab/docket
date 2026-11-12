"""SUBJECT: interfaces.http.startup -- the will-run line read from real pod queues and routines."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest
from tests.support import pods as _support_pods
from tests.support.pods import build_pod

from docket.interfaces.http import startup as _startup
from docket.kernel.home import current_home
from docket.tasks.application import queue as _queue
from docket.tasks.application import routines as _routines
from docket.tasks.application.repository import TaskRepository
from docket.tasks.domain.state import Status

pod_home = _support_pods.pod_home

SUBJECT = "docket.interfaces.http.startup"

_ROUTINE = """kind: routine
name: nightly
schedule: '@every 1h'
task:
  description: tidy the backlog
"""


def _seed(name: str, pending: int) -> None:
    build_pod(name, ("lead", "implementer"), codebase="/src/demo")
    for number in range(pending):
        _queue.enqueue_task_once(name, f"task {number}", "normal", channel="cli")


def test_a_home_with_nothing_pending_says_nothing(pod_home: Path) -> None:
    _seed("demo", 0)

    assert _startup.will_run() is None


def test_pending_tasks_are_counted_per_pod_and_settled_ones_are_not(pod_home: Path) -> None:
    _seed("demo", 3)
    _seed("web", 1)
    first = TaskRepository.for_pod("demo").list()[0]
    _queue.apply_transition("demo", first.id, Status.cancelled)

    assert _startup.will_run() == "will run 2 pending tasks in demo, 1 pending task in web"


def test_a_routine_already_due_is_named_and_looking_records_nothing(pod_home: Path) -> None:
    _seed("demo", 1)
    directory = current_home().pod_config_dir("demo") / "routines"
    directory.mkdir(parents=True)
    (directory / "nightly.yaml").write_text(_ROUTINE, encoding="utf-8")

    line = _startup.will_run()

    assert line == "will run 1 pending task in demo; 1 routine due in demo"
    assert not current_home().routines_state_file.exists()
    assert len(TaskRepository.for_pod("demo").list()) == 1
    assert _routines.fire_due(datetime.now(UTC).timestamp()) != []


def test_a_failure_reading_the_queues_is_no_line_and_no_error(
    pod_home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def _boom() -> list[str]:
        raise RuntimeError("no fleet")

    monkeypatch.setattr(_queue, "dispatchable_pods", _boom)

    assert _startup.will_run() is None
