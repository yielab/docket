"""An `identity/<role>` prompt at any scope is what the member's SOUL.md says, and the manifest hashes it.

See role-archetypes.spec.md "Built-in archetypes and legacy fidelity" and config-format.spec.md
"The `prompt` kind".
"""

from __future__ import annotations

import hashlib
from collections.abc import Iterator
from pathlib import Path

import pytest
from typer.testing import CliRunner

from docket.hops.application import manifest as _manifest
from docket.interfaces.cli.app import app
from docket.kernel import templates as _templates
from docket.kernel.home import Home, current_home, use_home

SUBJECT = "docket.teams.member_workspace"

_RUNNER = CliRunner()
_PROJECT = "demo"
_MEMBER = "demo-implementer"
_OPERATOR_MARKER = "OPERATOR-IDENTITY-MARKER"
_REPOSITORY_MARKER = "REPOSITORY-IDENTITY-MARKER"


def _identity_prompt(marker: str) -> str:
    return (
        "---\nkind: prompt\nname: implementer\nversion: 1.2.0\nlayer: identity\n"
        f"for: implementer\ninputs:\n  project: string\n---\n# SOUL.md\n\n{marker} for ${{project}}\n"
    )


def _write_identity(root: Path, marker: str) -> None:
    path = root / "prompts" / "identity" / "implementer.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(_identity_prompt(marker), encoding="utf-8")


def _cli(*args: str) -> str:
    result = _RUNNER.invoke(app, list(args))
    assert result.exit_code == 0, result.output
    return result.output


def _soul() -> str:
    return (current_home().workspace_dir(_MEMBER) / "SOUL.md").read_text(encoding="utf-8")


@pytest.fixture
def fresh_pod(tmp_path: Path) -> Iterator[Path]:
    """A fresh home with the demo pod initialised on a temp repository; returns the repository."""
    code = tmp_path / "code"
    code.mkdir()
    with use_home(Home(tmp_path / ".docket")):
        _cli("init", _PROJECT, str(code))
        yield code


def test_an_operator_identity_prompt_reaches_soul_on_reset(fresh_pod: Path) -> None:
    _write_identity(current_home().config_dir, _OPERATOR_MARKER)

    _cli("pod", "reset", _MEMBER, "--yes", "--pod", _PROJECT)

    assert f"{_OPERATOR_MARKER} for {_PROJECT}" in _soul()


def test_the_pod_overlay_text_wins_over_the_operator_text(fresh_pod: Path) -> None:
    _write_identity(current_home().config_dir, _OPERATOR_MARKER)
    repository_config = fresh_pod / ".docket"
    _write_identity(repository_config, _REPOSITORY_MARKER)

    _cli("pod", "update", str(repository_config), "--pod", _PROJECT, "--accept", "all")
    _cli("pod", "update", "--pod", _PROJECT)

    soul = _soul()
    assert f"{_REPOSITORY_MARKER} for {_PROJECT}" in soul
    assert _OPERATOR_MARKER not in soul


def test_the_manifest_hashes_the_identity_text_in_soul(fresh_pod: Path) -> None:
    """A text with no `${name}` is written as it is, so its hash is the hash of what SOUL.md holds."""
    path = current_home().config_dir / "prompts" / "identity" / "implementer.md"
    path.parent.mkdir(parents=True)
    path.write_text(
        "---\nkind: prompt\nname: implementer\nversion: 1.2.0\nlayer: identity\n"
        f"for: implementer\n---\n# SOUL.md\n\n{_OPERATOR_MARKER}\n",
        encoding="utf-8",
    )
    _cli("pod", "reset", _MEMBER, "--yes", "--pod", _PROJECT)

    layer = _manifest.identity_layer("implementer", _PROJECT)

    assert layer is not None and layer.prompt.scope == "operator"
    written = _soul()
    assert written.endswith("\n") and not written.endswith("\n\n")
    assert hashlib.sha256(written[:-1].encode("utf-8")).hexdigest() == layer.prompt.sha256


def test_with_no_override_soul_is_the_shipped_text_and_one_newline(fresh_pod: Path) -> None:
    shipped = _templates.PROMPT_TEMPLATES_DIR / "identity" / "implementer.md"
    body = shipped.read_text(encoding="utf-8").split("\n---\n", 1)[1].strip("\n")
    expected = body.replace("${project}", _PROJECT).replace("${role}", "implementer")

    _cli("pod", "reset", _MEMBER, "--yes", "--pod", _PROJECT)

    soul = _soul()
    assert soul.startswith(f"# SOUL.md — {_PROJECT} · implementer\n")
    assert (
        soul
        == expected.replace("${memberId}", _MEMBER)
        .replace("${sessionKey}", f"agent:{_PROJECT}:default")
        .replace("${objective}", _PROJECT)
        .replace("${stack}", "unknown")
        .replace("${workDir}", str(fresh_pod))
        .replace("${codebase}", str(fresh_pod))
        + "\n"
    )
