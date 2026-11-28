"""`docket.interfaces.cli.render.progress` -- the marks of a progress line follow the mode."""

from __future__ import annotations

from typing import Any, ClassVar

import pytest

from docket.interfaces.cli.render import progress as _progress

SUBJECT = "docket.interfaces.cli.render.progress"


def _record(
    event_type: str, payload: dict[str, Any], *, role: str = "implementer"
) -> dict[str, Any]:
    return {
        "ts": "2026-09-28T00:00:00Z",
        "session_id": "s1",
        "agent_role": role,
        "event_type": event_type,
        "payload": payload,
    }


class TestMarksFollowTheMode:
    """Every mark of a progress line comes from `ui` for the mode of that print."""

    _MARKS: ClassVar[dict[bool, dict[str, str]]] = {
        True: {"start": "->", "ok": "ok", "failed": "x", "wait": "!", "more": "..."},
        False: {"start": "▶", "ok": "✓", "failed": "✗", "wait": "⏸", "more": "…"},
    }

    @pytest.fixture(params=[True, False], ids=["plain", "terminal"])
    def marks(
        self, request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch
    ) -> dict[str, str]:
        monkeypatch.setattr(_progress.ui, "is_plain", lambda: request.param)
        return self._MARKS[request.param]

    def test_a_hops_start(self, marks: dict[str, str]) -> None:
        record = _record("tool_call", {"hop": "lead", "agent": "demo-lead"})
        assert _progress.render_event(record) == f"  {marks['start']} lead {marks['more']}"

    def test_a_tasks_start(self, marks: dict[str, str]) -> None:
        record = _record("session_start", {}, role="lead")
        assert _progress.render_event(record) == f"{marks['start']} lead {marks['more']}"

    def test_a_hops_end(self, marks: dict[str, str]) -> None:
        payload = {"role": "lead", "ok": True, "durationMs": 4000}
        line = _progress.render_event(_record("hop_finished", payload))
        assert line == f"  {marks['ok']} lead 4s"

    def test_a_failed_hops_end(self, marks: dict[str, str]) -> None:
        payload = {"role": "lead", "ok": False, "durationMs": 4000}
        line = _progress.render_event(_record("hop_finished", payload))
        assert line == f"  {marks['failed']} lead 4s"

    def test_an_approval_line(self, marks: dict[str, str]) -> None:
        asked = {"escalation": "esc-1", "kind": "gate", "prompt": "hop lead needs approval"}
        line = _progress.render_event(_record("escalation_asked", asked, role="lead"))
        assert line is not None
        assert line.startswith(f"{marks['wait']} lead needs approval: ")
