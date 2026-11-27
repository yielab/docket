"""The standing conditions a screen may warn about, each worded once and one line long."""

from __future__ import annotations

from docket.interfaces.cli.commands import setup as _setup
from docket.interfaces.cli.commands import setup_sandbox as _sandbox
from docket.interfaces.cli.render import ui
from docket.operator import load_catalog, unreached_warning


def no_endpoint() -> ui.Notice | None:
    """An error while no model endpoint resolves."""
    if _setup.readiness().endpoint.ok:
        return None
    return ui.Notice("error", "No model endpoint", "docket setup provider add <name>")


def sandbox_off() -> ui.Notice | None:
    """A warning while the sandbox is off."""
    if _sandbox.sandbox_state()["isolationEnabled"]:
        return None
    return ui.Notice(
        "warn",
        "Sandbox off: agent commands run with your permissions",
        "docket setup sandbox on",
    )


def console_only() -> ui.Notice | None:
    """A warning while nothing notifies beyond the console."""
    if unreached_warning(load_catalog().delivering()) is None:
        return None
    return ui.Notice(
        "warn", "Nothing notifies you beyond this console", "docket setup notify enable desktop"
    )


def standing() -> list[ui.Notice]:
    """The notices that hold, most severe first."""
    found = [no_endpoint(), sandbox_off(), console_only()]
    return [notice for notice in found if notice is not None]
