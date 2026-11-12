"""The unit that keeps `docket start` running: a systemd user unit and a LaunchAgent as text, and
where each lives. Pure; `service.py` writes them and calls the manager."""

from __future__ import annotations

import plistlib
from collections.abc import Sequence
from pathlib import Path

from docket.interfaces.http.sweeps import SERVE_STOP_GRACE_S, SWEEP_ABANDON_WAIT_S

UNIT_NAME = "docket-serve.service"
LAUNCH_LABEL = "com.docket.serve"
# The service exits 143 when a stop reached its deadline: that is a stop, not a failure.
_DEADLINE_EXIT = 143
# The service's own stop deadline, its wait for abandoned sweeps and a margin: the manager
# kills only after the service would have ended itself.
STOP_TIMEOUT_S = int(SERVE_STOP_GRACE_S + SWEEP_ABANDON_WAIT_S + 10)
_PLAIN = frozenset("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789/._-=:+@,")


def systemd_unit_path() -> Path:
    return Path.home() / ".config" / "systemd" / "user" / UNIT_NAME


def launch_agent_path() -> Path:
    return Path.home() / "Library" / "LaunchAgents" / f"{LAUNCH_LABEL}.plist"


def command_line(
    launcher: Sequence[str], flags: Sequence[str], default_token_file: Path
) -> list[str]:
    """The foreground command the unit runs: *launcher*, ``start --foreground``, the flags as
    given and, when none named a token file, *default_token_file*."""
    command = [*launcher, "start", "--foreground", *flags]
    if "--token-file" not in flags:
        command += ["--token-file", str(default_token_file)]
    return command


def _word(text: str) -> str:
    """One systemd command-line word: quoted when it holds anything but plain characters, with
    ``%`` and ``$`` doubled so the manager does not expand them."""
    text = text.replace("%", "%%").replace("$", "$$")
    if text and all(c in _PLAIN for c in text):
        return text
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def render_systemd_unit(command: Sequence[str], docket_home: str | None) -> str:
    """The user unit for *command*; *docket_home* is set in its environment when given."""
    environment = ["PYTHONUNBUFFERED=1"]
    if docket_home:
        environment.append(f"DOCKET_HOME={docket_home}")
    lines = [
        "# Written by `docket start`; `docket stop` removes it.",
        "[Unit]",
        "Description=docket service",
        "",
        "[Service]",
        f"ExecStart={' '.join(_word(part) for part in command)}",
        *(f"Environment={_word(item)}" for item in environment),
        "Restart=on-failure",
        "RestartSec=5",
        f"SuccessExitStatus={_DEADLINE_EXIT}",
        f"TimeoutStopSec={STOP_TIMEOUT_S}",
        "",
        "[Install]",
        "WantedBy=default.target",
        "",
    ]
    return "\n".join(lines)


def render_launch_agent(command: Sequence[str], docket_home: str | None, log_file: Path) -> str:
    """The LaunchAgent for *command*, logging stdout and stderr to *log_file*."""
    environment = {"PYTHONUNBUFFERED": "1"}
    if docket_home:
        environment["DOCKET_HOME"] = docket_home
    agent = {
        "Label": LAUNCH_LABEL,
        "ProgramArguments": list(command),
        "EnvironmentVariables": environment,
        "RunAtLoad": True,
        "KeepAlive": {"SuccessfulExit": False},
        "ExitTimeOut": STOP_TIMEOUT_S,
        "StandardOutPath": str(log_file),
        "StandardErrorPath": str(log_file),
    }
    return plistlib.dumps(agent, sort_keys=False).decode("utf-8")
