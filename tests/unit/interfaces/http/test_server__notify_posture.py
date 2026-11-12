"""`docket start` says once, at startup, when no channel delivers beyond the console
(operator-loop.spec.md Notifications 17): an unattended sweep parks tasks nobody would hear about,
and names what it is about to run (cli-interface.spec.md "What a service runs").
"""

from __future__ import annotations

import re

import pytest

from docket.interfaces.http import server
from docket.interfaces.http import startup as _startup
from docket.kernel import threads as _threads
from docket.operator import channel as _channel

SUBJECT = "docket.interfaces.http.server"


class _FakeServer:
    def __init__(self, *_a: object, **_k: object) -> None:
        pass

    def serve_forever(self) -> None:
        raise KeyboardInterrupt

    def server_close(self) -> None:
        pass


def _run(monkeypatch: pytest.MonkeyPatch, *, ran: list[str] | None = None) -> None:
    monkeypatch.setattr(
        server, "_run_sweeps", lambda *_a: ran.append("sweeps") if ran is not None else None
    )
    monkeypatch.setattr(_threads, "ContextHTTPServer", _FakeServer)
    monkeypatch.setenv("DOCKET_SERVE_TOKEN", "test-token")
    server.run_serve(port=0, interval=30)


def test_a_service_with_only_console_warns_at_startup(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _run(monkeypatch)
    out = capsys.readouterr().out
    assert "docket setup notify enable desktop" in out
    assert "docket inbox" in out


def test_a_service_with_a_delivering_channel_is_quiet(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _channel.enable_channel("desktop")
    _run(monkeypatch)
    out = capsys.readouterr().out
    assert "docket start  port=" in out
    assert "docket setup notify enable" not in out


def test_the_service_logs_what_it_will_run_before_its_first_sweep(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    ran: list[str] = []
    line = "will run 3 pending tasks in app-dev; 1 routine due in app-dev"

    def _will_run() -> str:
        ran.append("summary")
        return line

    monkeypatch.setattr(_startup, "will_run", _will_run)
    _run(monkeypatch, ran=ran)

    out = capsys.readouterr().out.splitlines()
    logged = [row for row in out if line in row]
    assert len(logged) == 1
    assert re.fullmatch(r"\S+Z \[serve\] " + re.escape(line), logged[0])
    assert ran == ["summary", "sweeps"]


def test_a_service_with_nothing_to_run_logs_no_will_run_line(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(_startup, "will_run", lambda: None)
    _run(monkeypatch)

    assert "will run" not in capsys.readouterr().out
