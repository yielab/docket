"""The sandbox setup commands: isolation and network posture; the tool-call gate is always on."""

from __future__ import annotations

import platform
import re
import sys
from enum import StrEnum

import typer
from rich.markup import escape

from docket.governance import security as _sec
from docket.governance.audit import audit_log
from docket.hops.gates import profile as _profile
from docket.interfaces.cli.commands import contract as _contract
from docket.interfaces.cli.render import ui
from docket.kernel.ports import SandboxAvailability
from docket.kernel.ports import jail as _jail
from docket.teams import fleet as _fleet
from docket.teams import network_posture as _np

sandbox_app = typer.Typer(
    name="sandbox",
    no_args_is_help=False,
    invoke_without_command=True,
)
read_app = typer.Typer(name="read", no_args_is_help=True)
sandbox_app.add_typer(
    read_app, name="read", help="Paths every sandbox may read, never write (the toolchain)."
)


class NetworkMode(StrEnum):
    none = "none"
    open = "open"


class ProfileChoice(StrEnum):
    lights_out = "lights-out"
    attended = "attended"


class BackendChoice(StrEnum):
    auto = "auto"
    docker = "docker"


NO_BACKEND_HINT = (
    "Linux needs kernel 5.13+ (landlock), macOS has seatbelt, or choose docker: "
    "docket setup sandbox backend docker"
)


def _off_label(state: str) -> str:
    return "off (explicit)" if state == "off" else state


_MISSING = {
    "linux": "Linux: a kernel with Landlock (>= 5.13)",
    "macos": "macOS: /usr/bin/sandbox-exec (ships with the OS)",
    "windows": "Windows: use WSL2; native runs without a sandbox",
    "other": "no sandbox backend exists for this platform",
}
_NOT_AVAILABLE = {
    "linux": "not available: Linux needs a kernel with Landlock (5.13 or newer).",
    "macos": "not available: macOS needs /usr/bin/sandbox-exec, which ships with the OS.",
    "windows": "not available on native Windows; use WSL2.",
    "other": "not available: no sandbox backend exists for this platform.",
}


def _platform_name() -> str:
    if sys.platform.startswith("linux"):
        return "linux"
    if sys.platform == "darwin":
        return "macos"
    if sys.platform in ("win32", "cygwin"):
        return "windows"
    return "other"


def _kernel() -> str | None:
    found = re.match(r"(\d+\.\d+)", platform.release())
    return found.group(1) if found else None


def _available(avail: SandboxAvailability) -> list[str]:
    return [
        name for name, ok in (("landlock", avail.landlock), ("seatbelt", avail.seatbelt)) if ok
    ] + (["docker"] if avail.docker else [])


def sandbox_lines() -> list[str]:
    """The ``Sandbox`` posture as printed by init, status and setup sandbox: line, then hint."""
    backend = _jail.sandbox_availability().backend
    plat = _platform_name()
    if _fleet.get_isolation_enabled():
        if backend == "none":
            return [f"Sandbox   on, but no backend is usable; turns are refused. {_MISSING[plat]}"]
        return [f"Sandbox   on ({backend}, network {_fleet.get_network_mode()})"]
    if backend == "none":
        return [f"Sandbox   {_NOT_AVAILABLE[plat]}"]
    return [
        "Sandbox   off. The agent's commands run with your user's permissions.",
        "          Turn it on: docket setup sandbox on",
    ]


def sandbox_state() -> dict[str, object]:
    """Isolation state, network mode and the per-platform probe, without writing anything."""
    avail = _jail.sandbox_availability()
    plat = _platform_name()
    lines = sandbox_lines()
    return {
        "gate": "always active",
        "isolation": _fleet.get_isolation_state(),
        "isolationEnabled": _fleet.get_isolation_enabled(),
        "network": _fleet.get_network_mode(),
        "networkEnforced": _np.global_posture().enforced,
        "backend": avail.backend,
        "platform": plat,
        "kernel": _kernel() if avail.landlock else None,
        "available": _available(avail),
        "missing": _MISSING[plat] if avail.backend == "none" else None,
        "readOnly": [str(p) for p in _fleet.get_read_only_paths()],
        "line": lines[0],
        "hint": lines[1].strip() if len(lines) > 1 else None,
    }


def _backend_report(state: dict[str, object]) -> str:
    backend = state["backend"]
    if backend == "none":
        return f"{ui.styled('error', 'none found')}. Needs {escape(str(state['missing']))}"
    if backend == "landlock" and state["kernel"]:
        return f"landlock (kernel {state['kernel']})"
    if backend == "docker" and _fleet.get_sandbox_backend() == "docker":
        return "docker (chosen; docket setup sandbox backend auto to go back)"
    return str(backend)


def _isolation_report() -> str:
    """The ``Sandbox`` line and its hint as one value, the line in the colour of its state."""
    line, *hints = (text.strip() for text in sandbox_lines())
    on = _fleet.get_isolation_enabled() and _jail.sandbox_availability().backend != "none"
    out = ui.styled("success" if on else "warn", line.removeprefix("Sandbox").strip())
    for hint in hints:
        label, _, command = hint.partition(": ")
        out += f" {escape(label)}: {ui.styled('accent', command)}"
    return out


def _network_report() -> str:
    posture = _np.global_posture()
    if posture.enforced:
        return ui.styled("success", posture.line)
    if posture.mode == "none":
        return ui.styled("warn" if posture.scope == "global" else "dim", posture.line)
    return ui.styled("dim", f"{posture.line} (a pod's network none still narrows it)")


def status(json_out: bool = False) -> int:
    """Print the gate, the probe report and the network posture; a read."""
    state = sandbox_state()
    if json_out:
        _contract.emit_json(state)
        return 0
    ui.header("sandbox")
    rows = [
        (
            "tool-call gate",
            f"{ui.styled('success', 'always active')} (policy engine + high-risk command classifier)",
        ),
        ("backend", _backend_report(state)),
        ("isolation", _isolation_report()),
        ("network", _network_report()),
    ]
    read_only = [str(path) for path in state["readOnly"]]  # type: ignore[attr-defined]
    if read_only:
        rows.append(("read-only", escape(", ".join(read_only))))
    ui.fields(rows)
    return 0


def isolate(want: str) -> int:
    """Turn workspace isolation on or off; ``on`` needs a usable backend."""
    if want == "off":
        _fleet.disable_workspace_isolation()
        audit_log("gates.isolate", "off")
        ui.success("Isolation off; tools run on the host")
        return 0
    avail = _jail.sandbox_availability()
    if avail.backend == "none":
        ui.error("No sandbox backend is usable", NO_BACKEND_HINT)
        return 1
    _fleet.apply_workspace_isolation()
    audit_log("gates.isolate", "on")
    ui.success(f"Isolation on (backend {avail.backend})")
    ui.dim("A turn with no usable backend is refused and audited, never run unsandboxed.")
    return 0


def turn_on_where_detected() -> None:
    """Record isolation on when nobody chose yet and this machine has a backend; a recorded choice
    and a host without one are left as they are, so no turn is ever refused for lack of a jail
    the operator never asked for."""
    if _fleet.get_isolation_state() != "off (default)":
        return
    backend = _jail.sandbox_availability().backend
    if backend == "none":
        return
    _fleet.apply_workspace_isolation()
    audit_log("gates.isolate", f"on (detected {backend})")


def network(want: str) -> int:
    """Record whether jailed tool calls may reach the network."""
    _fleet.set_network_mode(want)
    audit_log("gates.network", want)
    if want == "open":
        ui.success("Sandbox network open; a pod's network none still narrows it")
        return 0
    posture = _np.global_posture()
    if posture.enforced:
        ui.success(f"Sandbox network {posture.line}")
    else:
        ui.dim(f"Sandbox network {posture.line}")
    ui.dim("fetch runs in docket's own process and keeps its domain allowlist.")
    if not _fleet.get_isolation_enabled():
        ui.warn("Isolation is off: turns are refused until docket setup sandbox on")
    return 0


def backend(choice: str) -> int:
    """Record the sandbox backend choice: ``auto`` (landlock or seatbelt) or ``docker``."""
    _fleet.set_sandbox_backend(choice)
    audit_log("gates.backend", choice)
    if choice == "docker":
        ui.success("Sandbox backend docker; landlock and seatbelt are not used")
        if not _jail.docker_daemon_reachable():
            ui.warn("Docker is not reachable now: turns are refused until it is")
    else:
        ui.success("Sandbox backend auto: landlock on Linux, seatbelt on macOS")
    return 0


def read_add(path: str) -> int:
    """Record a read-only grant every sandbox reads and executes, never writes."""
    try:
        resolved = _fleet.add_read_only(path)
    except ValueError as exc:
        ui.error(f"Not granted: {exc}")
        return 1
    audit_log("gates.read", f"add {resolved}")
    ui.success(f"Sandboxes may read {resolved} (never write it)")
    if not _fleet.get_isolation_enabled():
        ui.dim("Isolation is off: it applies once docket setup sandbox on")
    return 0


def read_remove(path: str) -> int:
    """Drop a recorded read-only grant."""
    try:
        removed = _fleet.remove_read_only(path)
    except ValueError as exc:
        ui.error(str(exc))
        return 1
    audit_log("gates.read", f"remove {removed}")
    ui.success(f"Sandboxes no longer read {removed}")
    return 0


def classes() -> int:
    """List the built-in high-risk action classes."""
    ui.header("high-risk action classes")
    rows = []
    for cls in _sec.HIGH_RISK_PATTERNS:
        bins = ", ".join(cls.bins) if cls.bins else "none allowlisted; always asks"
        rows.append([cls.name, cls.description, cls.pattern, bins])
    ui.table(rows, ["CLASS", "DESCRIPTION", "PATTERN", "ALLOWLISTED BINS"])
    ui.dim("Every tool call that acts is classified before it runs; a match asks for approval.")
    return 0


@sandbox_app.callback(invoke_without_command=True)
def sandbox_callback(
    ctx: typer.Context,
    json_out: bool = typer.Option(False, "--json", help="Emit JSON"),
) -> None:
    """Workspace isolation and sandbox network (bare: show the state).

    Example: docket setup sandbox"""
    if ctx.invoked_subcommand is None:
        raise typer.Exit(status(json_out))


@sandbox_app.command("status")
def sandbox_status(json_out: bool = typer.Option(False, "--json", help="Emit JSON")) -> None:
    """Show the gate, isolation and network posture.

    Example: docket setup sandbox status --json"""
    raise typer.Exit(status(json_out))


@sandbox_app.command("on")
def sandbox_on() -> None:
    """Run tools inside a sandbox (landlock or seatbelt, or the chosen docker).

    Example: docket setup sandbox on"""
    rc = isolate("on")
    if rc == 0:
        _contract.next_step("docket setup")
    raise typer.Exit(rc)


@sandbox_app.command("off")
def sandbox_off() -> None:
    """Run tools on the host.

    Example: docket setup sandbox off"""
    rc = isolate("off")
    if rc == 0:
        _contract.next_step("docket setup")
    raise typer.Exit(rc)


@sandbox_app.command("backend")
def sandbox_backend(
    choice: BackendChoice = typer.Argument(..., help="auto or docker"),
) -> None:
    """Choose the backend: auto (landlock or seatbelt) or docker.

    Example: docket setup sandbox backend docker"""
    rc = backend(choice.value)
    _contract.next_step("docket setup sandbox")
    raise typer.Exit(rc)


@sandbox_app.command("network")
def sandbox_network(mode: NetworkMode = typer.Argument(..., help="none or open")) -> None:
    """Cut the sandbox's network (none) or leave it open.

    Example: docket setup sandbox network none"""
    rc = network(mode.value)
    _contract.next_step("docket setup sandbox")
    raise typer.Exit(rc)


@read_app.command("add")
def sandbox_read_add(path: str = typer.Argument(..., help="Absolute path to grant")) -> None:
    """Let every sandbox read and run PATH, never write it (a toolchain under your home).

    Example: docket setup sandbox read add ~/.nvm/versions/node/v22.17.1"""
    rc = read_add(path)
    _contract.next_step("docket setup sandbox")
    raise typer.Exit(rc)


@read_app.command("remove")
def sandbox_read_remove(path: str = typer.Argument(..., help="A recorded path")) -> None:
    """Stop granting PATH to sandboxes.

    Example: docket setup sandbox read remove ~/.nvm/versions/node/v22.17.1"""
    rc = read_remove(path)
    _contract.next_step("docket setup sandbox")
    raise typer.Exit(rc)


@sandbox_app.command("classes")
def sandbox_classes() -> None:
    """List the high-risk action classes that always ask.

    Example: docket setup sandbox classes"""
    raise typer.Exit(classes())


def profile(choice: str | None) -> int:
    """Show or record the fleet profile; recording ``lights-out`` lists the fleet-level gaps."""
    if choice is None:
        ui.console.print(f"Profile   {_fleet.get_profile()}", markup=False, highlight=False)
        return 0
    _fleet.set_profile(choice)
    audit_log("gates.profile", choice)
    if choice == "attended":
        ui.success("Profile attended; nothing extra is required before a task runs")
        return 0
    ui.success("Profile lights-out; a task is refused until every requirement holds")
    for violation in _profile.fleet_violations():
        ui.warn(f"{violation.requirement}: {violation.detail}. Fix: {violation.fix}")
    ui.dim("Per-pod requirements (external gate, secrets) show in docket status and docket setup.")
    return 0


def cmd_profile(
    choice: ProfileChoice | None = typer.Argument(None, help="lights-out or attended"),
) -> None:
    """Show or set the profile: lights-out refuses tasks until isolation, no network and a gate hold.

    Example: docket setup profile lights-out"""
    rc = profile(choice.value if choice else None)
    if choice:
        _contract.next_step("docket status")
    raise typer.Exit(rc)
