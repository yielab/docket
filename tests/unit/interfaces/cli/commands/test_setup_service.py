"""``docket setup service``: what an empty home lists, and an unknown name on remove."""

from __future__ import annotations

import json

from typer.testing import CliRunner

from docket.interfaces.cli.app import app

SUBJECT = "docket.interfaces.cli.commands.setup_service"

_runner = CliRunner()


def test_an_empty_home_lists_no_service_as_json() -> None:
    result = _runner.invoke(app, ["setup", "service", "list", "--json"])
    assert result.exit_code == 0, result.output
    assert json.loads(result.output) == []


def test_removing_an_unknown_service_fails_and_names_it() -> None:
    result = _runner.invoke(app, ["setup", "service", "remove", "crm"])
    assert result.exit_code == 1
    assert "No service named 'crm'" in result.output
