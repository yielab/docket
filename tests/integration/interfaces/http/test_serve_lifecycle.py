"""SUBJECT: interfaces.cli.commands.service -- `docket start` and `docket stop` as real processes."""

from __future__ import annotations

import os
import re
import signal
import subprocess
import sys
import textwrap
import time
from collections.abc import Iterator
from pathlib import Path

import pytest
from tests.support.service_process import read_until

SUBJECT = "docket.interfaces.cli.commands.service"

_BLOCKED_SWEEP = textwrap.dedent(
    """
    import sys, threading
    import docket.tasks.application.queue as q
    import docket.hops.application.sweep as d
    import docket.interfaces.http.sweeps as sweeps

    sweeps.SERVE_STOP_GRACE_S = 1.0
    release = threading.Event()
    q.dispatchable_pods = lambda: ["pod-x"]
    q.has_claimable_work = lambda project: True

    def _blocked(project, **kw):
        print("SWEEP-BLOCKED", flush=True)
        release.wait(60)
        return []

    d.dispatch_pod = _blocked
    from docket.__main__ import main
    sys.argv = ["docket", "start", "--foreground", "--port", "0", "--dispatch", "--interval", "3600"]
    main()
    """
)

_BROKEN_SWEEP = textwrap.dedent(
    """
    import sys
    import docket.tasks.application.queue as q

    def _boom():
        raise RuntimeError("listing is down")

    q.dispatchable_pods = _boom
    from docket.__main__ import main
    sys.argv = ["docket", "start", "--foreground", "--port", "0", "--dispatch", "--interval", "3600"]
    main()
    """
)


class _Machine:
    """One temporary DOCKET_HOME and the processes started against it."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.home = root / "home"
        self.env = {
            **os.environ,
            "HOME": str(root),
            "DOCKET_HOME": str(self.home),
            "PYTHONUNBUFFERED": "1",
        }
        self.env.pop("DOCKET_SERVE_TOKEN", None)
        self.pid_file = self.home / "state" / "serve.pid"
        self.procs: list[subprocess.Popen[str]] = []

    def spawn(self, *argv: str) -> subprocess.Popen[str]:
        proc = subprocess.Popen(
            argv,
            env=self.env,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        self.procs.append(proc)
        return proc

    def start(self, *flags: str) -> subprocess.Popen[str]:
        return self.spawn(
            sys.executable,
            "-m",
            "docket",
            "start",
            "--foreground",
            "--port",
            "0",
            "--interval",
            "3600",
            *flags,
        )

    def docket(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-m", "docket", *args],
            env=self.env,
            text=True,
            capture_output=True,
            timeout=60,
            check=False,
        )


@pytest.fixture
def machine(tmp_path: Path) -> Iterator[_Machine]:
    m = _Machine(tmp_path)
    yield m
    for proc in m.procs:
        if proc.poll() is None:
            proc.kill()
        proc.wait()


def test_one_sigterm_ends_a_service_whose_sweep_is_blocked(machine: _Machine) -> None:
    """The first signal alone ends the service after the grace and the abandon wait."""
    proc = machine.spawn(sys.executable, "-c", _BLOCKED_SWEEP)
    read_until(proc, "SWEEP-BLOCKED")
    assert machine.pid_file.read_text().split()[0] == str(proc.pid)

    began = time.monotonic()
    proc.send_signal(signal.SIGTERM)
    code = proc.wait(timeout=30)

    assert time.monotonic() - began < 1.0 + 5.0 + 10.0
    assert code == 143
    assert not machine.pid_file.exists()


def test_a_pid_file_naming_an_unrelated_live_process_is_not_a_service(machine: _Machine) -> None:
    bystander = machine.spawn(sys.executable, "-c", "import time; time.sleep(120)")
    machine.pid_file.parent.mkdir(parents=True)
    machine.pid_file.write_text(f"{bystander.pid}\n")

    stopped = machine.docket("stop")
    assert stopped.returncode == 0
    assert "not running" in stopped.stdout + stopped.stderr
    assert bystander.poll() is None

    machine.pid_file.write_text(f"{bystander.pid}\n")
    service = machine.start()
    try:
        read_until(service, "Approval API token")
        assert machine.pid_file.read_text().split()[0] == str(service.pid)
    finally:
        service.terminate()
        service.wait(timeout=30)


def test_starts_at_once_serve_once(machine: _Machine) -> None:
    racers = [machine.start() for _ in range(3)]
    deadline = time.monotonic() + 60
    while sum(r.poll() is None for r in racers) == len(racers) and time.monotonic() < deadline:
        time.sleep(0.1)
    time.sleep(1)
    winners = [r for r in racers if r.poll() is None]
    losers = [r for r in racers if r.poll() is not None]
    try:
        assert len(winners) == 1
        for loser in losers:
            assert loser.returncode == 1
            assert loser.stdout is not None
            assert f"pid {winners[0].pid}" in loser.stdout.read()
    finally:
        for winner in winners:
            winner.terminate()
            winner.wait(timeout=30)


def test_the_token_survives_a_restart_until_the_file_is_deleted(machine: _Machine) -> None:
    token_file = machine.root / "serve.token"
    seen: list[str] = []
    for _ in range(2):
        service = machine.start("--token-file", str(token_file))
        read_until(service, "Approval API token written")
        seen.append(token_file.read_text())
        assert machine.docket("stop").returncode == 0
        assert service.wait(timeout=30) == 0
    assert seen[0] == seen[1] and seen[0].strip()

    token_file.unlink()
    service = machine.start("--token-file", str(token_file))
    try:
        read_until(service, "Approval API token written")
        assert token_file.read_text() != seen[0]
    finally:
        service.terminate()
        service.wait(timeout=30)


def test_a_sweep_line_starts_with_the_time(machine: _Machine) -> None:
    proc = machine.spawn(sys.executable, "-c", _BROKEN_SWEEP)
    try:
        lines = read_until(proc, "could not list dispatchable pods")
    finally:
        proc.terminate()
        proc.wait(timeout=30)
    assert re.match(r"^\d{4}-\d\d-\d\dT", lines[-1])
    assert "[serve] sweep: could not list dispatchable pods" in lines[-1]
