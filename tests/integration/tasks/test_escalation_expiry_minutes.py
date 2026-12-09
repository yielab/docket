"""A task's ``escalationExpiryMinutes`` shortens the deadline of every escalation it opens.

Real dispatch over a scripted chat backend, real approval store and sweep; time moves only through
the clock seam (``claims_gone_stale``), never by sleeping.
"""

from __future__ import annotations

import datetime as dt
import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from tests.support.home import record_isolation_off
from tests.support.llm import final as _final
from tests.support.pods import build_pod
from tests.support.tasks import claims_gone_stale
from tests.support.trace import trace_events as _trace_events

from docket.agent.ports import ChatMessage, ChatResponse, TokenUsage, ToolCall, assistant
from docket.governance.policy import install_policies
from docket.hops.application import driver as _dr
from docket.hops.application import sweep as _sweep
from docket.hops.application.driver import DocketDriver
from docket.interfaces.cli.commands import pod as _pod
from docket.kernel import clock as _clock
from docket.kernel.home import Home, use_home
from docket.kernel.operator_contract import Escalation
from docket.platform import list_escalations
from docket.tasks.application import escalation_sweep as _escalation_sweep
from docket.tasks.application import queue as _queue
from docket.tasks.application.repository import TaskRepository
from docket.tasks.domain.task import TaskRecord
from docket.teams import fleet as _fleet
from docket.teams import pod_settings as _pod_settings

SUBJECT = "docket.tasks.application.expiry"

_BASH = ToolCall(id="c1", name="bash", arguments=json.dumps({"command": "rm -rf build"}))
_CONSULT = {
    "kind": "decision",
    "message": "Which store should the cache use?",
    "options": [
        {"id": "redis", "label": "Redis", "description": "fast"},
        {"id": "sqlite", "label": "SQLite", "description": "simple"},
    ],
    "recommendation": {"optionId": "sqlite", "rationale": "no new service"},
}


@pytest.fixture(autouse=True)
def _expiry_home(tmp_path: Path) -> Iterator[None]:
    home = tmp_path / ".docket"
    (home / "state" / "workspaces" / "projects").mkdir(parents=True)
    (home / "state" / "fleet.json").write_text(json.dumps({"agents": [], "bindings": []}))
    with use_home(Home(home)):
        record_isolation_off(home)
        yield


class _Backend:
    def __init__(self, responses: list[ChatResponse]) -> None:
        self._responses = list(responses)

    def complete(self, messages: list[ChatMessage], **_: Any) -> ChatResponse:
        return self._responses.pop(0)


def _calls(call: ToolCall) -> ChatResponse:
    return ChatResponse(
        ok=True,
        message=assistant("", [call]),
        finish_reason="tool_calls",
        usage=TokenUsage(5, 5),
    )


def _consult() -> ToolCall:
    return ToolCall(id="c1", name="consult", arguments=json.dumps({"questions": [_CONSULT]}))


def _park(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    call: ToolCall,
    *,
    minutes: int | None,
    pod_hours: tuple[str, int] | None = None,
) -> TaskRecord:
    """Dispatch one task whose implementer issues *call*, which parks it; the parked task."""
    workspace = tmp_path / "codebase"
    workspace.mkdir()
    build_pod("demo", _pod.pod.DEFAULT_POD_ROLES, codebase=str(workspace))
    install_policies()
    _fleet.meta_set("demo-implementer", "codebase", str(workspace))
    _fleet.meta_set("demo-implementer", "verifyCmd", "true")
    _fleet.meta_set(
        "demo-lead", "approvalMode", _pod_settings.PodSettings.coerce("approvalMode", "park")
    )
    _fleet.meta_set(
        "demo-lead", "requireVerify", _pod_settings.PodSettings.coerce("requireVerify", "true")
    )
    if pod_hours is not None:
        key, hours = pod_hours
        _fleet.meta_set("demo-lead", key, _pod_settings.PodSettings.coerce(key, str(hours)))
    backend = _Backend([_final("plan"), _calls(call)])
    driver = DocketDriver(backend_factory=lambda model_name: backend)
    monkeypatch.setattr(_dr, "default_driver", lambda: driver)
    options = {} if minutes is None else {"escalation_expiry_minutes": minutes}
    _queue.enqueue_task_once("demo", "in-place task", channel="cli", **options)
    _sweep.dispatch_pod("demo", turn_timeout=60, max_tasks=1)
    return _the_parked_task()


def _the_parked_task() -> TaskRecord:
    (task,) = TaskRepository.for_pod("demo").list()
    return task


def _the_escalation() -> Escalation:
    (pending,) = list_escalations(state="pending")
    return pending


def _window(escalation: Escalation) -> dt.timedelta:
    """How long after it was asked the escalation expires."""
    asked = _clock.parse_iso(escalation.asked_at)
    expires = _clock.parse_iso(escalation.expires_at or "")
    assert asked is not None and expires is not None
    return expires - asked


def _near(window: dt.timedelta, hours: float) -> bool:
    return abs(window - dt.timedelta(hours=hours)) < dt.timedelta(minutes=2)


class TestAParkedApproval:
    def test_a_task_shorter_than_the_pod_expires_when_it_says_and_fails(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        task = _park(tmp_path, monkeypatch, _BASH, minutes=240)
        assert task.status == "waiting_approval"
        escalation = _the_escalation()
        assert escalation.kind == "approval"
        assert _near(_window(escalation), 4)

        with claims_gone_stale(3.9):
            assert _escalation_sweep.sweep_escalations() == 0
        assert _the_parked_task().status == "waiting_approval"

        with claims_gone_stale(4.1):
            assert _escalation_sweep.sweep_escalations() == 1
        failed = _the_parked_task()
        assert (failed.status, failed.failure_kind) == ("failed", "approval_expired")
        assert [e["event_type"] for e in _trace_events("demo")].count("approval_task_denied") == 1

    def test_a_task_longer_than_the_pod_keeps_the_pod_window(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _park(tmp_path, monkeypatch, _BASH, minutes=5000)

        escalation = _the_escalation()
        assert _near(_window(escalation), 24)
        with claims_gone_stale(5):
            assert _escalation_sweep.sweep_escalations() == 0
        with claims_gone_stale(24.1):
            assert _escalation_sweep.sweep_escalations() == 1

    def test_a_task_without_the_option_keeps_the_pod_window(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _park(tmp_path, monkeypatch, _BASH, minutes=None)

        assert _near(_window(_the_escalation()), 24)

    def test_the_pod_setting_in_force_when_the_deadline_is_stamped_is_the_cap(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _park(tmp_path, monkeypatch, _BASH, minutes=5000, pod_hours=("approvalExpiryHours", 2))

        assert _near(_window(_the_escalation()), 2)


class TestAParkedQuestion:
    def test_a_task_shorter_than_the_pod_expires_its_question_when_it_says(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        task = _park(tmp_path, monkeypatch, _consult(), minutes=90)
        assert task.status == "waiting_input"
        escalation = _the_escalation()
        assert escalation.kind == "consult"
        assert _near(_window(escalation), 1.5)

        with claims_gone_stale(1.6):
            assert _escalation_sweep.sweep_escalations() == 1
        assert _the_parked_task().status == "blocked"

    def test_a_task_longer_than_the_pod_keeps_the_pod_window(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _park(tmp_path, monkeypatch, _consult(), minutes=5000)

        assert _near(_window(_the_escalation()), 72)

    def test_the_pod_setting_in_force_when_the_deadline_is_stamped_is_the_cap(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _park(tmp_path, monkeypatch, _consult(), minutes=5000, pod_hours=("inputExpiryHours", 3))

        assert _near(_window(_the_escalation()), 3)
