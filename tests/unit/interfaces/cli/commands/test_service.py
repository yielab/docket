"""`docket start` and `docket stop` -- the pid file, the already-running refusal and the stop."""

from __future__ import annotations

import fcntl
import os
import signal
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest
from tests.support.fakes import FakeProcess
from typer.testing import CliRunner

from docket.interfaces.cli.app import app
from docket.interfaces.cli.commands import service as _service
from docket.interfaces.cli.commands import service_options as _service_options
from docket.interfaces.cli.commands import service_unit as _unit
from docket.interfaces.http import startup as _startup
from docket.kernel.home import Home, current_home, use_home

SUBJECT = "docket.interfaces.cli.commands.service"

runner = CliRunner()


@pytest.fixture
def home(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake_process: FakeProcess
) -> Iterator[Path]:
    """A home in a temporary HOME, on a host with no service manager (``fake_process`` stands
    in for the real one, so no test can reach a real ``systemctl``)."""
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    monkeypatch.setattr(sys, "argv", ["/opt/docket/bin/docket"])
    with use_home(Home(tmp_path / "home")):
        current_home().serve_pid_file.parent.mkdir(parents=True)
        yield tmp_path / "home"


@pytest.fixture
def host(home: Path, fake_process: FakeProcess, monkeypatch: pytest.MonkeyPatch) -> FakeProcess:
    """The same host as Linux with a ``systemctl`` and a ``loginctl``, and a service that answers;
    on a macOS runner it would look for ``launchctl`` and fall back to a blocking foreground."""
    monkeypatch.setattr(sys, "platform", "linux")
    fake_process.binaries = {"systemctl", "loginctl"}
    fake_process.answer = lambda argv: (0, "Linger=no\n" if argv[0] == "loginctl" else "")
    return fake_process


@pytest.fixture
def answers(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, int]]:
    """Every wait for ``/health``, answered at once; the list records ``(host, port)``."""
    seen: list[tuple[str, int]] = []
    monkeypatch.setattr(
        _service, "_wait_healthy", lambda host, port, seconds: seen.append((host, port)) or True
    )
    return seen


class _FakeService:
    """A service as the lock shows it: ``serve.pid`` locked and naming ``pid`` until it has
    received ``dies_after`` SIGTERMs, when the lock is released."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch, dies_after: int) -> None:
        self.pid = 424242
        self.signals: list[int] = []
        self.dies_after = dies_after
        path = current_home().serve_pid_file
        self._fd: int | None = os.open(path, os.O_RDWR | os.O_CREAT, 0o600)
        fcntl.flock(self._fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        os.write(self._fd, f"{self.pid}\n".encode())

        def _kill(pid: int, sig: int) -> None:
            assert pid == self.pid
            self.signals.append(sig)
            if len(self.signals) >= self.dies_after:
                self.release()

        monkeypatch.setattr(_service.os, "kill", _kill)

    def release(self) -> None:
        if self._fd is not None:
            os.close(self._fd)
            self._fd = None


@pytest.fixture
def services() -> Iterator[list[_FakeService]]:
    made: list[_FakeService] = []
    yield made
    for service in made:
        service.release()


def test_is_running_follows_the_lock_on_the_pid_file(
    home: Path, monkeypatch: pytest.MonkeyPatch, services: list[_FakeService]
) -> None:
    assert not _service.is_running()
    services.append(_FakeService(monkeypatch, dies_after=1))
    assert _service.is_running()
    assert _service.running_pid() == 424242
    services[0].release()
    assert not _service.is_running()


def test_a_pid_file_naming_a_live_process_without_the_lock_is_not_running(home: Path) -> None:
    current_home().serve_pid_file.write_text(f"{os.getpid()}\n")
    assert _service.running_pid() is None


def test_stop_with_nothing_running_exits_zero(home: Path) -> None:
    assert runner.invoke(app, ["stop"]).exit_code == 0


def test_stop_sends_one_signal_when_the_service_exits(
    home: Path, monkeypatch: pytest.MonkeyPatch, services: list[_FakeService]
) -> None:
    fake = _FakeService(monkeypatch, dies_after=1)
    services.append(fake)
    assert runner.invoke(app, ["stop", "--wait", "1"]).exit_code == 0
    assert fake.signals == [signal.SIGTERM]
    assert not current_home().serve_pid_file.exists()


def test_stop_sends_a_second_signal_when_sweeps_hang(
    home: Path, monkeypatch: pytest.MonkeyPatch, services: list[_FakeService]
) -> None:
    fake = _FakeService(monkeypatch, dies_after=2)
    services.append(fake)
    assert runner.invoke(app, ["stop", "--wait", "0"]).exit_code == 0
    assert fake.signals == [signal.SIGTERM, signal.SIGTERM]


def test_stop_outwaits_the_service_abandoning_its_sweeps(
    home: Path, monkeypatch: pytest.MonkeyPatch, services: list[_FakeService]
) -> None:
    """After the second signal the service waits SWEEP_ABANDON_WAIT_S for its sweeps before it
    exits, so stop must wait longer than that before it advises a kill."""
    from docket.interfaces.http.sweeps import SWEEP_ABANDON_WAIT_S

    waits: list[float] = []
    monkeypatch.setattr(_service, "_wait_gone", lambda _pid, s: waits.append(s) or len(waits) > 1)
    fake = _FakeService(monkeypatch, dies_after=3)
    services.append(fake)

    assert runner.invoke(app, ["stop", "--wait", "0"]).exit_code == 0
    assert waits[1] > SWEEP_ABANDON_WAIT_S


def test_stop_waits_by_default_for_the_services_own_deadline(home: Path) -> None:
    from docket.interfaces.http.sweeps import SERVE_STOP_GRACE_S

    result = runner.invoke(app, ["stop", "--help"])
    assert f"{SERVE_STOP_GRACE_S:g}" in result.output


def test_start_refuses_when_already_running(
    host: FakeProcess, monkeypatch: pytest.MonkeyPatch, services: list[_FakeService]
) -> None:
    services.append(_FakeService(monkeypatch, dies_after=9))
    result = runner.invoke(app, ["start"])
    assert result.exit_code == 1
    assert "424242" in result.output
    assert host.commands == [] and not _unit.systemd_unit_path().exists()


def test_start_holds_the_lock_while_serving_and_removes_the_file_after(
    home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: list[tuple[str, int | None]] = []

    def _fake_run_serve(**_kw: object) -> None:
        seen.append((current_home().serve_pid_file.read_text().strip(), _service.running_pid()))

    monkeypatch.setattr("docket.interfaces.http.server.run_serve", _fake_run_serve)
    assert runner.invoke(app, ["start", "--foreground"]).exit_code == 0
    assert seen == [(str(os.getpid()), os.getpid())]
    assert not current_home().serve_pid_file.exists()


def test_mcp_refuses_the_flags_that_print_to_stdout(home: Path) -> None:
    assert runner.invoke(app, ["start", "--mcp", "--telegram"]).exit_code == 2
    assert runner.invoke(app, ["start", "--mcp", "--token-file", "/x/t"]).exit_code == 2


def test_the_removed_dispatch_flag_is_an_unknown_option(host: FakeProcess) -> None:
    result = runner.invoke(app, ["start", "--dispatch"])

    assert result.exit_code == 2
    assert host.commands == [] and not _unit.systemd_unit_path().exists()
    assert "--dispatch" not in runner.invoke(app, ["start", "--help"]).output


def test_read_only_without_mcp_is_refused(home: Path) -> None:
    result = runner.invoke(app, ["start", "--read-only"])
    assert result.exit_code == 2
    assert "applies to the MCP server" in result.output


def test_mcp_read_only_serves_the_read_tools_only(
    home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: list[bool] = []
    monkeypatch.setattr(
        "docket.interfaces.cli.commands.mcp.serve_stdio",
        lambda read_only=False: seen.append(read_only) or 0,
    )
    assert runner.invoke(app, ["start", "--mcp", "--read-only"]).exit_code == 0
    assert seen == [True]


@pytest.mark.parametrize(
    ("args", "expected"), [([], "127.0.0.1"), (["--bind", "127.0.0.2"], "127.0.0.2")]
)
def test_start_passes_bind_to_run_serve(
    home: Path, monkeypatch: pytest.MonkeyPatch, args: list[str], expected: str
) -> None:
    """`start --bind` reaches run_serve; the default stays loopback."""
    seen: list[object] = []
    monkeypatch.setattr(
        "docket.interfaces.http.server.run_serve", lambda **kw: seen.append(kw.get("bind"))
    )

    assert runner.invoke(app, ["start", "--foreground", *args]).exit_code == 0
    assert seen == [expected]


def _unit_text() -> str:
    return _unit.systemd_unit_path().read_text(encoding="utf-8")


def test_start_writes_the_unit_enables_it_and_says_four_things(
    host: FakeProcess, answers: list[tuple[str, int]]
) -> None:
    result = runner.invoke(app, ["start", "--port", "7400"])

    assert result.exit_code == 0, result.output
    assert host.commands[:2] == [
        ["systemctl", "--user", "daemon-reload"],
        ["systemctl", "--user", "enable", "--now", "docket-serve.service"],
    ]
    exec_line = next(x for x in _unit_text().splitlines() if x.startswith("ExecStart="))
    token = current_home().root / "token"
    assert exec_line == (
        f"ExecStart=/opt/docket/bin/docket start --foreground --port 7400 --token-file {token}"
    )
    assert answers == [("127.0.0.1", 7400)]
    lines = [line.split(" ", 1)[1] for line in result.output.strip().splitlines()]
    assert lines == [
        "docket is running (pid ?, port 7400).",
        "It comes back at login. To survive a reboot with nobody logged in, run: "
        "loginctl enable-linger",
        "Log: journalctl --user -u docket-serve -f",
        "Turn it off with: docket stop",
    ]


def test_a_user_with_linger_on_is_told_it_comes_back_after_a_reboot(
    host: FakeProcess, answers: list[tuple[str, int]]
) -> None:
    host.answer = lambda argv: (0, "Linger=yes\n" if argv[0] == "loginctl" else "")

    result = runner.invoke(app, ["start"])

    assert "It comes back after a reboot." in result.output
    assert "enable-linger" not in result.output


def test_a_token_file_given_stays_and_no_second_one_is_added(
    host: FakeProcess, answers: list[tuple[str, int]], tmp_path: Path
) -> None:
    runner.invoke(app, ["start", "--token-file", str(tmp_path / "t")])

    assert _unit_text().count("--token-file") == 1
    assert f"--token-file {tmp_path / 't'}\n" in _unit_text()


def test_a_home_that_is_not_the_default_is_named_in_the_unit(
    host: FakeProcess, answers: list[tuple[str, int]]
) -> None:
    runner.invoke(app, ["start"])

    assert f"Environment=DOCKET_HOME={current_home().root}\n" in _unit_text()


def test_a_service_that_does_not_answer_prints_its_log_and_exits_one(
    host: FakeProcess, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(_service, "_wait_healthy", lambda *a: False)
    host.answer = lambda argv: (0, "boom: no config\n" if argv[0] == "journalctl" else "")

    result = runner.invoke(app, ["start"])

    assert result.exit_code == 1
    assert "boom: no config" in result.output
    assert ["journalctl", "--user", "-u", "docket-serve", "-n", "10", "--no-pager"] in host.commands


def test_on_macos_start_loads_a_launch_agent(
    home: Path,
    fake_process: FakeProcess,
    answers: list[tuple[str, int]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(sys, "platform", "darwin")
    fake_process.binaries = {"launchctl"}
    uid = os.getuid()

    result = runner.invoke(app, ["start", "--port", "7400"])

    plist = _unit.launch_agent_path()
    assert result.exit_code == 0, result.output
    assert fake_process.commands == [
        ["launchctl", "bootout", f"gui/{uid}/com.docket.serve"],
        ["launchctl", "bootstrap", f"gui/{uid}", str(plist)],
    ]
    assert f"Log: {home / 'logs' / 'service.log'}" in result.output
    assert "It comes back when you log in." in result.output
    assert (home / "logs").is_dir()


def test_without_a_service_manager_start_runs_in_the_foreground_and_says_so(
    home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    served: list[object] = []
    monkeypatch.setattr("docket.interfaces.http.server.run_serve", lambda **kw: served.append(kw))

    result = runner.invoke(app, ["start"])

    assert result.exit_code == 0
    assert (
        "No systemd or launchd here: running in the foreground. Ctrl-C stops it." in result.output
    )
    assert len(served) == 1
    assert not _unit.systemd_unit_path().exists()


def test_a_manager_that_cannot_reload_leaves_no_unit_and_serves_in_the_foreground(
    host: FakeProcess, monkeypatch: pytest.MonkeyPatch
) -> None:
    host.answer = lambda argv: (
        (1, "Failed to connect to bus") if argv[0] == "systemctl" else (0, "")
    )
    served: list[object] = []
    monkeypatch.setattr("docket.interfaces.http.server.run_serve", lambda **kw: served.append(kw))

    result = runner.invoke(app, ["start"])

    assert result.exit_code == 0
    assert "running in the foreground" in result.output
    assert len(served) == 1 and not _unit.systemd_unit_path().exists()
    assert host.commands == [["systemctl", "--user", "daemon-reload"]]


def test_foreground_writes_no_unit_and_calls_no_manager(
    host: FakeProcess, monkeypatch: pytest.MonkeyPatch
) -> None:
    served: list[object] = []
    monkeypatch.setattr("docket.interfaces.http.server.run_serve", lambda **kw: served.append(kw))

    assert runner.invoke(app, ["start", "--foreground"]).exit_code == 0

    assert len(served) == 1 and host.commands == []
    assert not _unit.systemd_unit_path().exists()


def test_a_random_port_needs_the_foreground(host: FakeProcess) -> None:
    result = runner.invoke(app, ["start", "--port", "0"])

    assert result.exit_code == 2
    assert "--foreground" in result.output
    assert host.commands == [] and not _unit.systemd_unit_path().exists()


def test_the_foreground_service_tells_the_lock_its_port(
    home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: list[int | None] = []

    def _fake_run_serve(**kw: object) -> None:
        on_listening = kw["on_listening"]
        assert callable(on_listening)
        on_listening(7400)
        seen.append(_service.running_port())

    monkeypatch.setattr("docket.interfaces.http.server.run_serve", _fake_run_serve)
    assert runner.invoke(app, ["start", "--foreground"]).exit_code == 0
    assert seen == [7400]


def test_stop_disables_the_unit_waits_and_deletes_it(
    host: FakeProcess, answers: list[tuple[str, int]]
) -> None:
    runner.invoke(app, ["start"])
    host.commands.clear()

    result = runner.invoke(app, ["stop"])

    assert result.exit_code == 0, result.output
    assert host.commands == [["systemctl", "--user", "disable", "--now", "docket-serve.service"]]
    assert not _unit.systemd_unit_path().exists()
    assert "docket stopped." in result.output


def test_on_macos_stop_boots_the_agent_out_and_deletes_the_plist(
    home: Path,
    fake_process: FakeProcess,
    answers: list[tuple[str, int]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(sys, "platform", "darwin")
    fake_process.binaries = {"launchctl"}
    runner.invoke(app, ["start"])
    fake_process.commands.clear()

    result = runner.invoke(app, ["stop"])

    assert fake_process.commands == [
        ["launchctl", "bootout", f"gui/{os.getuid()}/com.docket.serve"]
    ]
    assert not _unit.launch_agent_path().exists()
    assert "docket stopped." in result.output


def test_stop_with_a_unit_signals_a_service_the_manager_does_not_hold(
    host: FakeProcess, monkeypatch: pytest.MonkeyPatch, services: list[_FakeService]
) -> None:
    _unit.systemd_unit_path().parent.mkdir(parents=True)
    _unit.systemd_unit_path().write_text("[Service]\n")
    fake = _FakeService(monkeypatch, dies_after=1)
    services.append(fake)
    real_wait = _service._wait_gone
    waits: list[float] = []

    def _first_wait_gives_up(pid: int, seconds: float) -> bool:
        waits.append(seconds)
        return False if len(waits) == 1 else real_wait(pid, seconds)

    monkeypatch.setattr(_service, "_wait_gone", _first_wait_gives_up)

    result = runner.invoke(app, ["stop", "--wait", "1"])

    assert result.exit_code == 0, result.output
    assert fake.signals == [signal.SIGTERM] and not _unit.systemd_unit_path().exists()
    assert result.output.count("docket stopped.") == 1


def _exec_line() -> str:
    return next(x for x in _unit_text().splitlines() if x.startswith("ExecStart="))


def test_a_bare_start_with_nothing_saved_runs_on_the_defaults(
    host: FakeProcess, answers: list[tuple[str, int]]
) -> None:
    result = runner.invoke(app, ["start"])

    assert result.exit_code == 0, result.output
    token = current_home().root / "token"
    assert _exec_line() == (
        f"ExecStart=/opt/docket/bin/docket start --foreground --token-file {token}"
    )
    assert answers == [("127.0.0.1", 7331)]


def test_the_options_given_are_saved_and_a_later_bare_start_reuses_them(
    host: FakeProcess, answers: list[tuple[str, int]]
) -> None:
    assert runner.invoke(app, ["start", "--port", "7400", "--interval", "5"]).exit_code == 0
    assert runner.invoke(app, ["stop"]).exit_code == 0
    assert not _unit.systemd_unit_path().exists()
    assert _service_options.load() == {"port": 7400, "interval": 5}

    assert runner.invoke(app, ["start"]).exit_code == 0

    assert " --port 7400 --interval 5 --token-file " in _exec_line()
    assert answers[-1] == ("127.0.0.1", 7400)


def test_an_option_given_replaces_only_its_own_saved_value(
    host: FakeProcess, answers: list[tuple[str, int]]
) -> None:
    runner.invoke(app, ["start", "--port", "7400", "--bind", "127.0.0.2"])
    runner.invoke(app, ["stop"])

    runner.invoke(app, ["start", "--port", "7500"])

    assert " --port 7500 --bind 127.0.0.2 --token-file " in _exec_line()
    assert _service_options.load() == {"port": 7500, "bind": "127.0.0.2"}
    assert answers[-1] == ("127.0.0.2", 7500)


def test_a_token_file_is_saved_as_an_absolute_path(
    host: FakeProcess,
    answers: list[tuple[str, int]],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(tmp_path)

    runner.invoke(app, ["start", "--token-file", "t"])

    assert _service_options.load() == {"token_file": str(tmp_path / "t")}


def test_a_start_the_service_does_not_answer_saves_nothing(
    host: FakeProcess, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(_service, "_wait_healthy", lambda *a: False)

    assert runner.invoke(app, ["start", "--port", "7400"]).exit_code == 1

    assert _service_options.load() == {}


def test_foreground_neither_reads_nor_writes_the_saved_options(
    host: FakeProcess, monkeypatch: pytest.MonkeyPatch
) -> None:
    _service_options.save({"port": 7400, "interval": 5, "telegram": True})
    served: list[dict[str, object]] = []
    monkeypatch.setattr("docket.interfaces.http.server.run_serve", lambda **kw: served.append(kw))

    assert runner.invoke(app, ["start", "--foreground", "--port", "7500"]).exit_code == 0

    assert (served[0]["port"], served[0]["interval"], served[0]["telegram"]) == (7500, 30, False)
    assert _service_options.load() == {"port": 7400, "interval": 5, "telegram": True}


def test_the_foreground_fallback_serves_the_merged_options_and_saves_them(
    home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    served: list[dict[str, object]] = []
    monkeypatch.setattr("docket.interfaces.http.server.run_serve", lambda **kw: served.append(kw))
    _service_options.save({"interval": 5})

    assert runner.invoke(app, ["start", "--port", "7400"]).exit_code == 0

    assert (served[0]["port"], served[0]["interval"]) == (7400, 5)
    assert "dispatch" not in served[0]
    assert _service_options.load() == {"port": 7400, "interval": 5}


def test_start_names_what_it_is_about_to_run_before_its_four_lines(
    host: FakeProcess, answers: list[tuple[str, int]], monkeypatch: pytest.MonkeyPatch
) -> None:
    line = "will run 3 pending tasks in app-dev; 1 routine due in app-dev"
    monkeypatch.setattr(_startup, "will_run", lambda: line)

    result = runner.invoke(app, ["start"])

    said = [row.split(" ", 1)[1] for row in result.output.strip().splitlines()]
    assert len(said) == 5 and said[0] == line


def test_start_with_nothing_pending_prints_no_will_run_line(
    host: FakeProcess, answers: list[tuple[str, int]], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(_startup, "will_run", lambda: None)

    result = runner.invoke(app, ["start"])

    assert len(result.output.strip().splitlines()) == 4
    assert "will run" not in result.output
