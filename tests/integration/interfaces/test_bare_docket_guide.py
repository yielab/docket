"""The bare `docket` guide.

All tests invoke the CLI in-process via CliRunner, inside a `use_home` block on a
temp directory so tests are hermetic and never touch
the real ~/.docket.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from tests.support.cli import run_cli_in_home as _run
from typer.testing import CliRunner

from docket.interfaces.cli.commands import setup as _setup
from docket.interfaces.cli.render import ui

SUBJECT = "docket.interfaces.cli.render.help"

_runner = CliRunner()

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

META: dict[str, Any] = {
    "kind": "project",
    "name": "My Shop",
    "model": "anthropic/claude-sonnet-4-6",
    "stack": "Node.js",
    "codebase": "/home/testuser/Sites/myshop",
    "sessionKey": "agent:myshop:default",
    "projectKey": "default",
}

# Agent registration + channel bindings live in fleet.json.
FLEET_CONFIG: dict[str, Any] = {
    "agents": [{"id": "myshop"}],
    "bindings": [],
    "security": {},
}


def _setup_agent(tmp_path: Path, agent_id: str = "myshop") -> Path:
    """Create a minimal agent workspace + fleet.json in tmp_path."""
    oc_dir = tmp_path / ".docket"
    oc_dir.mkdir()

    agent_ws = oc_dir / "state" / "workspaces" / "projects" / agent_id
    (agent_ws / "memory").mkdir(parents=True)

    (agent_ws / ".docket-meta.json").write_text(json.dumps(META))
    (agent_ws / "SOUL.md").write_text("# SOUL\n")
    (agent_ws / "MEMORY.md").write_text("# MEMORY\n")

    (oc_dir / "state").mkdir(parents=True, exist_ok=True)
    (oc_dir / "state" / "fleet.json").write_text(json.dumps(FLEET_CONFIG))

    return oc_dir


# ---------------------------------------------------------------------------
# default invocation — no subcommand
# ---------------------------------------------------------------------------


class TestDefaultInvocation:
    def test_no_args_prints_state_free_command_guide(self, tmp_path: Path) -> None:
        """Bare docket is concise and does not render the fleet implicitly."""
        oc_dir = _setup_agent(tmp_path)
        rc, out, _ = _run([], oc_dir)
        assert rc == 0
        assert "docket init" in out
        assert "docket status" in out
        assert "myshop" not in out

    def test_piped_output_starts_with_the_tagline_and_no_drawing(self, tmp_path: Path) -> None:
        """Off a terminal the guide opens with the tagline sentence, as the golden reads it."""
        _, out, _ = _run([], _setup_agent(tmp_path))
        assert out.splitlines()[0] == ui.TAGLINE
        assert "|___|" not in out

    def test_a_home_without_an_endpoint_ends_with_the_setup_pointer(self, tmp_path: Path) -> None:
        """The guide points at setup while no model endpoint resolves."""
        _, out, _ = _run([], _setup_agent(tmp_path))
        assert out.splitlines()[-1] == "Not set up yet? docket setup"

    def test_a_home_whose_endpoint_resolves_prints_no_setup_pointer(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Once the endpoint resolves the guide stops asking for setup."""
        piece = _setup.Piece("model endpoint", True, "lead -> local/m", "")
        monkeypatch.setattr(_setup, "readiness", lambda: _setup.Readiness(endpoint=piece))
        rc, out, _ = _run([], _setup_agent(tmp_path))
        assert rc == 0
        assert "Not set up yet?" not in out
        assert "docket status" in out
