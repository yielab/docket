"""The start and stop commands: the background service and its two-stage stop."""

from __future__ import annotations

import contextlib
import fcntl
import os
import shutil
import signal
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Sequence
from pathlib import Path

import typer

from docket.interfaces.cli.commands import contract as _contract
from docket.interfaces.cli.commands import mcp as _mcp
from docket.interfaces.cli.commands import service_options as _options
from docket.interfaces.cli.commands import service_unit as _unit
from docket.interfaces.cli.render import ui
from docket.interfaces.http import server as _server
from docket.interfaces.http import startup as _startup
from docket.interfaces.http.sweeps import SERVE_STOP_GRACE_S, SWEEP_ABANDON_WAIT_S
from docket.kernel import clock as _clock
from docket.kernel.home import current_home
from docket.kernel.ports import process as _process

# The service waits SWEEP_ABANDON_WAIT_S for its sweeps once it abandons them, then exits.
_ABANDON_S = SWEEP_ABANDON_WAIT_S + 10
# How long `docket start` waits for a service it handed to the manager to answer `/health`.
_HEALTH_WAIT_S = 10.0
_LOG_LINES = 10
_FALLBACK = "No systemd or launchd here: running in the foreground. Ctrl-C stops it."
# A concurrent probe (`status`) holds a shared lock for microseconds; a starter retries past it.
_LOCK_TRIES = 5


def _read_lock_lines(fd: int) -> list[str] | None:
    """The lines in the locked file: the holder writes its pid just after taking the lock and its
    port once it listens, so wait a moment for the first."""
    for _ in range(100):
        try:
            text = os.pread(fd, 64, 0).decode("ascii", "replace").strip()
            if text:
                int(text.splitlines()[0])
                return text.splitlines()
        except (OSError, ValueError):
            pass
        time.sleep(0.02)
    return None


def _lock_holder() -> list[str] | None:
    """What the process holding the lock on ``serve.pid`` wrote there (pid, then port), or None."""
    try:
        fd = os.open(current_home().serve_pid_file, os.O_RDONLY)
    except OSError:
        return None
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
        except BlockingIOError:
            return _read_lock_lines(fd)
        return None
    finally:
        os.close(fd)


def running_pid() -> int | None:
    """The pid of the `docket start` that holds the lock on ``serve.pid``, or None."""
    lines = _lock_holder()
    return int(lines[0]) if lines else None


def running_port() -> int | None:
    """The port the running service listens on, once it has written it, else None."""
    lines = _lock_holder()
    if lines and len(lines) > 1 and lines[1].isdigit():
        return int(lines[1])
    return None


def is_running() -> bool:
    """True when another process holds the lock on ``serve.pid``."""
    return running_pid() is not None


def _take_lock() -> int | None:
    """Take the exclusive lock on ``serve.pid`` and return its fd, or None when another process
    holds it. The file is checked to be the one at the path, so a lock on a file a stopping
    service just unlinked is not taken for the live one."""
    path = current_home().serve_pid_file
    path.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(_LOCK_TRIES * 4):
        fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            os.close(fd)
            if attempt >= _LOCK_TRIES:
                return None
            time.sleep(0.02)
            continue
        try:
            current = os.stat(path)
        except FileNotFoundError:
            os.close(fd)
            continue
        held = os.fstat(fd)
        if (held.st_dev, held.st_ino) == (current.st_dev, current.st_ino):
            return fd
        os.close(fd)
    return None


def _wait_gone(pid: int, seconds: float) -> bool:
    deadline = _clock.monotonic() + seconds
    while _clock.monotonic() < deadline:
        if running_pid() != pid:
            return True
        time.sleep(0.1)
    return running_pid() != pid


# The start options a service is run with, as `docket start` declares them.
_OPTION_NAMES = ("port", "bind", "interval", "telegram", "token_file")


def _launcher() -> list[str]:
    """The command that started this process, as an absolute path a manager can run."""
    first = sys.argv[0]
    if not first or os.path.basename(first) == "__main__.py":
        return [sys.executable, "-m", "docket"]
    if os.sep not in first:
        first = shutil.which(first) or first
    return [os.path.abspath(first)]


def _given_options(ctx: typer.Context) -> dict[str, object]:
    """The service options the user typed; a token file is made absolute."""
    given: dict[str, object] = {}
    for name in _OPTION_NAMES:
        source = ctx.get_parameter_source(name)
        if source is None or source.name != "COMMANDLINE":
            continue
        value = ctx.params[name]
        if name == "token_file":
            value = os.path.abspath(os.path.expanduser(str(value)))
        given[name] = value
    return given


def _manager() -> str | None:
    """The service manager this host has: ``"systemd"``, ``"launchd"`` or None."""
    if sys.platform == "darwin":
        return "launchd" if _process.which("launchctl") else None
    if sys.platform.startswith("linux") and _process.which("systemctl"):
        return "systemd"
    return None


def _log_file() -> Path:
    return current_home().root / "logs" / "service.log"


def _wait_healthy(host: str, port: int, seconds: float) -> bool:
    """True once ``GET /health`` on *host*:*port* answers 200, within *seconds*."""
    deadline = _clock.monotonic() + seconds
    host = f"[{host}]" if ":" in host else host
    while True:
        try:
            with urllib.request.urlopen(f"http://{host}:{port}/health", timeout=1) as reply:
                if reply.status == 200:
                    return True
        except (OSError, ValueError, urllib.error.URLError):
            pass
        if _clock.monotonic() >= deadline:
            return False
        time.sleep(0.2)


def _probe_host(bind: str) -> str:
    return {"0.0.0.0": "127.0.0.1", "::": "::1", "": "127.0.0.1"}.get(bind, bind)


def _log_tail(manager: str) -> str:
    if manager == "systemd":
        _, out = _process.run_command(
            ["journalctl", "--user", "-u", "docket-serve", "-n", str(_LOG_LINES), "--no-pager"]
        )
        return out.strip()
    try:
        return "\n".join(_log_file().read_text(encoding="utf-8").splitlines()[-_LOG_LINES:])
    except OSError:
        return ""


def _lingering() -> bool:
    code, out = _process.run_command(
        ["loginctl", "show-user", str(os.getuid()), "--property=Linger"]
    )
    return code == 0 and "Linger=yes" in out


def _install_unit(manager: str, command: Sequence[str]) -> tuple[Path, bool]:
    """Write the unit for *command*, hand it to the manager and start it: the unit's path, and
    False when the manager cannot be used here (the unit is removed again)."""
    root = current_home().root
    docket_home = None if root == Path.home() / ".docket" else str(root.absolute())
    if manager == "systemd":
        path = _unit.systemd_unit_path()
        text = _unit.render_systemd_unit(command, docket_home)
    else:
        path = _unit.launch_agent_path()
        text = _unit.render_launch_agent(command, docket_home, _log_file())
        _log_file().parent.mkdir(parents=True, exist_ok=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    if manager == "systemd":
        usable, _ = _process.run_command(["systemctl", "--user", "daemon-reload"])
        if usable != 0:
            path.unlink(missing_ok=True)
            return path, False
        code, out = _process.run_command(
            ["systemctl", "--user", "enable", "--now", _unit.UNIT_NAME]
        )
    else:
        domain = f"gui/{os.getuid()}"
        _process.run_command(["launchctl", "bootout", f"{domain}/{_unit.LAUNCH_LABEL}"])
        code, out = _process.run_command(["launchctl", "bootstrap", domain, str(path)])
        if code != 0:
            path.unlink(missing_ok=True)
            return path, False
    if code != 0:
        ui.error(f"The service manager refused the unit: {out.strip()}", "Run `docket stop`")
        raise typer.Exit(1)
    return path, True


def _start_managed(options: dict[str, object], port: int, bind: str) -> bool:
    """Hand the service to the host's manager and report; False when there is none to use."""
    manager = _manager()
    if manager is None:
        return False
    token = current_home().root.absolute() / "token"
    command = _unit.command_line(_launcher(), _options.flags(options), token)
    will_run = _startup.will_run()
    _, usable = _install_unit(manager, command)
    if not usable:
        return False
    if will_run:
        ui.info(will_run)
    if not _wait_healthy(_probe_host(bind), port, _HEALTH_WAIT_S):
        ui.error(f"docket did not answer on port {port}", "Its last log lines:")
        for line in _log_tail(manager).splitlines():
            ui.dim(line)
        ui.hint("docket stop, then docket start --foreground to see why")
        raise typer.Exit(1)
    pid = running_pid()
    ui.success(f"docket is running (pid {pid if pid is not None else '?'}, port {port}).")
    if manager == "launchd":
        ui.info("It comes back when you log in.")
        ui.info(f"Log: {_log_file()}")
    else:
        ui.info(
            "It comes back after a reboot."
            if _lingering()
            else "It comes back at login. To survive a reboot with nobody logged in, run: "
            "loginctl enable-linger"
        )
        ui.info("Log: journalctl --user -u docket-serve -f")
    ui.info("Turn it off with: docket stop")
    return True


def _save_options(options: dict[str, object]) -> None:
    """Keep *options* for the next bare `docket start`; a home that cannot be written to is said,
    not fatal, because the service is up."""
    try:
        _options.save(options)
    except OSError as exc:
        ui.warn(f"The service options were not saved: {exc}")


def cmd_start(
    ctx: typer.Context,
    port: int = typer.Option(
        _options.DEFAULTS["port"], "--port", "-p", help="Port to bind (default 7331)"
    ),
    bind: str = typer.Option(
        _options.DEFAULTS["bind"],
        "--bind",
        help="Listen address (default 127.0.0.1, loopback only; any other is reachable off this host)",
    ),
    interval: int = typer.Option(
        _options.DEFAULTS["interval"],
        "--interval",
        "-i",
        help="Sweep refresh interval in seconds (default 30); a wait step ends at its own deadline",
    ),
    telegram: bool = typer.Option(
        False, "--telegram", help="Also long-poll docket's own Telegram bot (needs a stored token)"
    ),
    mcp: bool = typer.Option(
        False, "--mcp", help="Serve the control plane as an MCP server on stdio instead"
    ),
    read_only: bool = typer.Option(
        False, "--read-only", help="With --mcp: register only the read tools (no writes)"
    ),
    token_file: str | None = typer.Option(
        None,
        "--token-file",
        help="Write the bearer token to this file (0600) instead of printing it",
    ),
    foreground: bool = typer.Option(
        False,
        "--foreground",
        help="Run the service in this terminal and block, with no unit and no service manager",
    ),
) -> None:
    """Turn the background service on: the local HTTP API, sweeps, and what you turn on.

    Returns once the service answers; the system's service manager (systemd or launchd) keeps it
    running after you close the terminal, after a crash and after a reboot. Binds 127.0.0.1
    unless --bind says otherwise. Runs every pod's queue (spends budget), due routines and
    schedules, and serves /status.json /metrics /health. Before it starts it names what it will
    run. The options you give are saved and a later bare `docket start` reuses them; an option
    given replaces its saved value. --telegram polls the Telegram bot, --foreground runs it
    here and blocks (no manager, no unit, nothing saved), --mcp serves docket's tools over stdio
    and runs nothing else (--mcp --read-only offers only the read tools). Turn it off with
    `docket stop`.

    Example: docket start --port 7400
    """

    _process.make_non_dumpable()
    if read_only and not mcp:
        ui.error("--read-only applies to the MCP server", "Add --mcp")
        raise typer.Exit(2)
    if mcp:
        if telegram or token_file is not None:
            ui.error("--mcp serves stdio on its own", "Drop --telegram and --token-file")
            raise typer.Exit(2)

        raise typer.Exit(_mcp.serve_stdio(read_only=read_only))

    if not foreground:
        options = _options.merge(_options.load(), _given_options(ctx))
        port = int(str(options.get("port", port)))
        bind = str(options.get("bind", bind))
        interval = int(str(options.get("interval", interval)))
        telegram = bool(options.get("telegram", telegram))
        token_file = str(options["token_file"]) if "token_file" in options else token_file
        if port == 0:
            ui.error("--port 0 picks a random port", "Give a port, or add --foreground")
            raise typer.Exit(2)
        if is_running():
            ui.error(f"docket is already running (pid {running_pid()})", "Run `docket stop` first")
            raise typer.Exit(1)
        started = _start_managed(options, port, bind)
        _save_options(options)
        if started:
            return
        ui.info(_FALLBACK)

    lock_fd = _take_lock()
    if lock_fd is None:
        ui.error(f"docket is already running (pid {running_pid()})", "Run `docket stop` first")
        raise typer.Exit(1)

    pid_file = current_home().serve_pid_file
    os.ftruncate(lock_fd, 0)
    os.write(lock_fd, f"{os.getpid()}\n".encode("ascii"))
    released = False

    def _release() -> None:
        nonlocal released
        if released:
            return
        released = True
        with contextlib.suppress(OSError):
            pid_file.unlink()
        os.close(lock_fd)

    def _announce(listening: int) -> None:
        os.pwrite(lock_fd, f"{os.getpid()}\n{listening}\n".encode("ascii"), 0)

    try:
        _server.run_serve(
            port=port,
            bind=bind,
            interval=interval,
            telegram=telegram,
            token_file=token_file,
            before_exit=_release,
            on_listening=_announce,
        )
    finally:
        _release()


def _stop_unit(wait: int) -> bool:
    """Turn the manager's unit off and delete it; False when there is none. A service the lock
    still shows afterwards is not the manager's, and the caller stops it by signal."""
    if sys.platform == "darwin":
        path = _unit.launch_agent_path()
        off = ["launchctl", "bootout", f"gui/{os.getuid()}/{_unit.LAUNCH_LABEL}"]
    else:
        path = _unit.systemd_unit_path()
        off = ["systemctl", "--user", "disable", "--now", _unit.UNIT_NAME]
    if not path.is_file():
        return False
    _process.run_command(off, timeout_s=_unit.STOP_TIMEOUT_S + 10)
    pid = running_pid()
    if pid is not None:
        _wait_gone(pid, wait + _ABANDON_S)
    path.unlink(missing_ok=True)
    return True


def cmd_stop(
    wait: int = typer.Option(
        int(SERVE_STOP_GRACE_S),
        "--wait",
        help="Seconds to let running sweeps finish before abandoning them",
    ),
) -> None:
    """Turn the background service off: let sweeps finish, then abandon them if they hang.

    With the service manager's unit present, stops it there and deletes the unit, so it does not
    come back. A service started with --foreground gets one signal and --wait seconds to exit; a
    second signal abandons any sweep still running (the service does so itself after 15 s).
    A service is the process holding the lock on serve.pid, so a stale pid file is not one.

    Example: docket stop
    """
    unit = _stop_unit(wait)
    pid = running_pid()
    if pid is None:
        with contextlib.suppress(OSError):
            current_home().serve_pid_file.unlink()
        if unit:
            ui.success("docket stopped.")
            _contract.next_step("docket start")
        else:
            ui.info("docket is not running.")
        return

    os.kill(pid, signal.SIGTERM)
    if not _wait_gone(pid, wait):
        ui.warn(f"Still running after {wait}s; abandoning the running sweeps.")
        with contextlib.suppress(ProcessLookupError):
            os.kill(pid, signal.SIGTERM)
        if not _wait_gone(pid, _ABANDON_S):
            ui.error(f"docket (pid {pid}) did not exit", f"Run `kill -9 {pid}`")
            raise typer.Exit(1)
    with contextlib.suppress(OSError):
        current_home().serve_pid_file.unlink()
    ui.success("docket stopped.")
    _contract.next_step("docket start")
