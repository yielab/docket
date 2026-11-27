"""The standing notices: each condition worded once, most severe first."""

from __future__ import annotations

import pytest

from docket.interfaces.cli.commands import notices
from docket.interfaces.cli.commands import setup as _setup
from docket.interfaces.cli.commands import setup_sandbox as _sandbox
from docket.interfaces.cli.render import ui

SUBJECT = "docket.interfaces.cli.commands.notices"


def _world(
    monkeypatch: pytest.MonkeyPatch, *, endpoint: bool, sandbox: bool, delivering: list[str]
) -> None:
    piece = _setup.Piece("model endpoint", endpoint, "", "")
    monkeypatch.setattr(_setup, "readiness", lambda: _setup.Readiness(endpoint=piece))
    monkeypatch.setattr(_sandbox, "sandbox_state", lambda: {"isolationEnabled": sandbox})
    monkeypatch.setattr(notices, "load_catalog", lambda: _Catalog(delivering))


class _Catalog:
    def __init__(self, delivering: list[str]) -> None:
        self._delivering = delivering

    def delivering(self) -> list[str]:
        return self._delivering


def test_every_condition_holds_and_the_endpoint_error_comes_first(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _world(monkeypatch, endpoint=False, sandbox=False, delivering=[])
    assert notices.standing() == [
        ui.Notice("error", "No model endpoint", "docket setup provider add <name>"),
        ui.Notice(
            "warn",
            "Sandbox off: agent commands run with your permissions",
            "docket setup sandbox on",
        ),
        ui.Notice(
            "warn", "Nothing notifies you beyond this console", "docket setup notify enable desktop"
        ),
    ]


def test_a_ready_machine_has_no_standing_notice(monkeypatch: pytest.MonkeyPatch) -> None:
    _world(monkeypatch, endpoint=True, sandbox=True, delivering=["desktop"])
    assert notices.standing() == []
    assert notices.no_endpoint() is None
    assert notices.sandbox_off() is None
    assert notices.console_only() is None


def test_each_notice_stands_alone(monkeypatch: pytest.MonkeyPatch) -> None:
    _world(monkeypatch, endpoint=True, sandbox=False, delivering=["desktop"])
    assert [n.command for n in notices.standing()] == ["docket setup sandbox on"]
    _world(monkeypatch, endpoint=True, sandbox=True, delivering=[])
    assert [n.level for n in notices.standing()] == ["warn"]


def test_a_notice_is_one_line_of_plain_words(monkeypatch: pytest.MonkeyPatch) -> None:
    _world(monkeypatch, endpoint=False, sandbox=False, delivering=[])
    for notice in notices.standing():
        assert "\n" not in notice.text and "[" not in notice.text
        assert notice.command.startswith("docket setup ")
