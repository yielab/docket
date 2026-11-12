"""The service unit as text: the systemd user unit and the LaunchAgent."""

from __future__ import annotations

import plistlib
from pathlib import Path

import pytest

from docket.interfaces.cli.commands import service_unit as _unit
from docket.interfaces.http.sweeps import SERVE_STOP_GRACE_S, SWEEP_ABANDON_WAIT_S

SUBJECT = "docket.interfaces.cli.commands.service_unit"

_COMMAND = [
    "/opt/docket/bin/docket",
    "start",
    "--foreground",
    "--telegram",
    "--port",
    "7400",
    "--token-file",
    "/home/u/.docket/token",
]


def test_the_systemd_unit_is_this_text() -> None:
    assert _unit.render_systemd_unit(_COMMAND, None) == (
        "# Written by `docket start`; `docket stop` removes it.\n"
        "[Unit]\n"
        "Description=docket service\n"
        "\n"
        "[Service]\n"
        "ExecStart=/opt/docket/bin/docket start --foreground --telegram --port 7400"
        " --token-file /home/u/.docket/token\n"
        "Environment=PYTHONUNBUFFERED=1\n"
        "Restart=on-failure\n"
        "RestartSec=5\n"
        "SuccessExitStatus=143\n"
        "TimeoutStopSec=30\n"
        "\n"
        "[Install]\n"
        "WantedBy=default.target\n"
    )


def test_the_stop_timeout_is_the_services_deadline_and_its_abandon_wait_and_a_margin() -> None:
    assert int(SERVE_STOP_GRACE_S + SWEEP_ABANDON_WAIT_S + 10) == _unit.STOP_TIMEOUT_S
    unit = _unit.render_systemd_unit(_COMMAND, None)
    assert f"TimeoutStopSec={_unit.STOP_TIMEOUT_S}\n" in unit


def test_a_home_other_than_the_default_reaches_the_unit_and_a_path_with_a_space_is_quoted() -> None:
    command = ["/opt/my docket/docket", "start", "--foreground", "--token-file", "/h/100%/token"]
    unit = _unit.render_systemd_unit(command, "/srv/my home")
    assert (
        'ExecStart="/opt/my docket/docket" start --foreground --token-file "/h/100%%/token"\n'
        in unit
    )
    assert 'Environment="DOCKET_HOME=/srv/my home"\n' in unit


def test_the_unit_holds_no_token_value() -> None:
    unit = _unit.render_systemd_unit(_COMMAND, None)
    assert "DOCKET_SERVE_TOKEN" not in unit and "Bearer" not in unit


def test_flags_stay_in_the_order_given_and_a_token_file_is_added_only_when_none_was() -> None:
    launcher = ["/opt/docket/bin/docket"]
    home_token = Path("/home/u/.docket/token")
    assert _unit.command_line(launcher, ["--port", "7400", "--telegram"], home_token) == [
        "/opt/docket/bin/docket",
        "start",
        "--foreground",
        "--port",
        "7400",
        "--telegram",
        "--token-file",
        "/home/u/.docket/token",
    ]
    given = ["--token-file", "/x/t", "--telegram"]
    assert _unit.command_line(launcher, given, home_token)[2:] == ["--foreground", *given]


def test_the_launch_agent_keeps_the_service_up_until_it_exits_cleanly() -> None:
    text = _unit.render_launch_agent(_COMMAND, "/srv/home", Path("/srv/home/logs/service.log"))
    assert plistlib.loads(text.encode()) == {
        "Label": "com.docket.serve",
        "ProgramArguments": _COMMAND,
        "EnvironmentVariables": {"PYTHONUNBUFFERED": "1", "DOCKET_HOME": "/srv/home"},
        "RunAtLoad": True,
        "KeepAlive": {"SuccessfulExit": False},
        "ExitTimeOut": 30,
        "StandardOutPath": "/srv/home/logs/service.log",
        "StandardErrorPath": "/srv/home/logs/service.log",
    }


def test_the_launch_agent_without_a_home_sets_no_docket_home() -> None:
    text = _unit.render_launch_agent(_COMMAND, None, Path("/l.log"))
    assert plistlib.loads(text.encode())["EnvironmentVariables"] == {"PYTHONUNBUFFERED": "1"}


@pytest.mark.parametrize(
    ("path", "tail"),
    [
        (_unit.systemd_unit_path, ".config/systemd/user/docket-serve.service"),
        (_unit.launch_agent_path, "Library/LaunchAgents/com.docket.serve.plist"),
    ],
)
def test_each_unit_lives_under_the_users_home(
    path: object, tail: str, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    assert path() == tmp_path / tail  # type: ignore[operator]
