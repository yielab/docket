"""SUBJECT: interfaces.cli.commands.service -- `docket start` and `docket stop` against a service
manager, the real CLI and the real service with a fake `systemctl` on PATH that records its calls
and runs what the unit's ExecStart says."""

from __future__ import annotations

import contextlib
import json
import os
import signal
import socket
import subprocess
import sys
import textwrap
import time
import urllib.request
from collections.abc import Iterator
from pathlib import Path

import pytest
from tests.support.service_process import read_until

SUBJECT = "docket.interfaces.cli.commands.service"

_SYSTEMCTL = textwrap.dedent(
    f"""\
    #!{sys.executable}
    import json, os, shlex, signal, subprocess, sys, time

    state = os.environ["FAKE_MANAGER_DIR"]
    argv = sys.argv[1:]
    with open(state + "/calls.jsonl", "a") as calls:
        calls.write(json.dumps(argv) + "\\n")
    if argv[:3] == ["--user", "enable", "--now"]:
        env, command = dict(os.environ), []
        for line in open(os.path.expanduser("~/.config/systemd/user/docket-serve.service")):
            if line.startswith("ExecStart="):
                command = shlex.split(line[len("ExecStart="):])
            if line.startswith("Environment="):
                key, _, value = shlex.split(line[len("Environment="):])[0].partition("=")
                env[key] = value
        service = subprocess.Popen(
            command, env=env, stdin=subprocess.DEVNULL, start_new_session=True,
            stdout=open(state + "/service.log", "a"), stderr=subprocess.STDOUT,
        )
        open(state + "/pid", "w").write(str(service.pid))
    if argv[:3] == ["--user", "disable", "--now"]:
        pid = int(open(state + "/pid").read())
        os.kill(pid, signal.SIGTERM)
        for _ in range(300):
            try:
                os.kill(pid, 0)
            except ProcessLookupError:
                break
            time.sleep(0.1)
    """
)
_LOGINCTL = f"#!{sys.executable}\nprint('Linger=no')\n"


def _free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


def _answers(port: int) -> bool:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=1) as reply:
            return bool(reply.status == 200)
    except OSError:
        return False


class _Machine:
    """A temporary HOME and DOCKET_HOME, and a PATH holding only the fake manager's programs."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.home = root / "docket-home"
        self.bin = root / "bin"
        self.bin.mkdir()
        self.state = root / "manager"
        self.state.mkdir()
        self.env = {
            "HOME": str(root),
            "DOCKET_HOME": str(self.home),
            "PATH": str(self.bin),
            "FAKE_MANAGER_DIR": str(self.state),
            "PYTHONUNBUFFERED": "1",
        }
        self.unit = root / ".config" / "systemd" / "user" / "docket-serve.service"
        self.procs: list[subprocess.Popen[str]] = []

    def install_manager(self) -> None:
        for name, text in (("systemctl", _SYSTEMCTL), ("loginctl", _LOGINCTL)):
            (self.bin / name).write_text(text)
            (self.bin / name).chmod(0o755)

    def calls(self) -> list[list[str]]:
        path = self.state / "calls.jsonl"
        if not path.exists():
            return []
        return [json.loads(line) for line in path.read_text().splitlines()]

    def docket(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-m", "docket", *args],
            env=self.env,
            text=True,
            capture_output=True,
            timeout=90,
            check=False,
        )

    def spawn(self, *args: str) -> subprocess.Popen[str]:
        proc = subprocess.Popen(
            [sys.executable, "-m", "docket", *args],
            env=self.env,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        self.procs.append(proc)
        return proc

    def reap(self) -> None:
        for proc in self.procs:
            if proc.poll() is None:
                proc.kill()
            proc.wait()
        pid_file = self.state / "pid"
        if pid_file.exists():
            with contextlib.suppress(ProcessLookupError, ValueError):
                os.kill(int(pid_file.read_text()), signal.SIGKILL)


@pytest.fixture
def machine(tmp_path: Path) -> Iterator[_Machine]:
    m = _Machine(tmp_path)
    yield m
    m.reap()


def test_start_hands_the_service_to_the_manager_and_stop_takes_it_back(
    machine: _Machine,
) -> None:
    machine.install_manager()
    port = _free_port()

    started = machine.docket("start", "--dispatch", "--port", str(port), "--interval", "3600")

    assert started.returncode == 0, started.stdout + started.stderr
    assert machine.calls() == [
        ["--user", "daemon-reload"],
        ["--user", "enable", "--now", "docket-serve.service"],
    ]
    unit = machine.unit.read_text()
    assert (
        f"start --foreground --port {port} --interval 3600 --dispatch"
        f" --token-file {machine.home}/token\n"
    ) in unit
    assert f"Environment=DOCKET_HOME={machine.home}\n" in unit
    assert _answers(port)
    said = [line.split(" ", 1)[1] for line in started.stdout.strip().splitlines()]
    assert len(said) == 4
    assert said[0].startswith("docket is running (pid ") and said[0].endswith(f"port {port}).")
    assert said[2] == "Log: journalctl --user -u docket-serve -f"
    assert said[3] == "Turn it off with: docket stop"
    token = (machine.home / "token").read_text()

    report = json.loads(machine.docket("setup", "--json").stdout)
    (piece,) = [p for p in report["pieces"] if p["name"] == "background service"]
    assert piece["ok"] is True and f"port {port}" in piece["reason"]

    stopped = machine.docket("stop")

    assert stopped.returncode == 0, stopped.stdout + stopped.stderr
    assert "docket stopped." in stopped.stdout
    assert machine.calls()[-1] == ["--user", "disable", "--now", "docket-serve.service"]
    assert not machine.unit.exists()
    assert not _answers(port)
    assert (machine.home / "token").read_text() == token


def test_with_no_manager_on_the_path_start_serves_in_the_foreground_until_one_sigterm(
    machine: _Machine,
) -> None:
    port = _free_port()
    proc = machine.spawn("start", "--port", str(port), "--interval", "3600")

    seen = read_until(proc, "Approval API token")

    assert any("No systemd or launchd here: running in the foreground" in line for line in seen)
    assert not machine.unit.exists()
    assert _answers(port)
    began = time.monotonic()
    proc.send_signal(signal.SIGTERM)
    assert proc.wait(timeout=30) == 0
    assert time.monotonic() - began < 15


def test_foreground_writes_no_unit_and_leaves_the_manager_alone(machine: _Machine) -> None:
    machine.install_manager()
    port = _free_port()
    proc = machine.spawn("start", "--foreground", "--port", str(port), "--interval", "3600")

    read_until(proc, "Approval API token")

    assert machine.calls() == [] and not machine.unit.exists()
    assert machine.docket("stop").returncode == 0
    assert proc.wait(timeout=30) == 0
    assert machine.calls() == []
