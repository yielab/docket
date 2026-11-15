"""A pod's verify command travels in `pod.yaml`: export writes it, update sets it on the implementers.

See pod-blueprints.spec.md "Pod manifests: apply" (requirement 17) and "Pod manifests: export".
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

from docket.interfaces.cli.app import app
from docket.kernel.home import Home, current_home, use_home
from docket.teams import fleet as _fleet

SUBJECT = "docket.teams.apply.write"

_RUNNER = CliRunner()
_PROJECT = "demo"
_IMPLEMENTER = "demo-implementer"


def _cli(*args: str, code: int = 0) -> str:
    result = _RUNNER.invoke(app, list(args))
    assert result.exit_code == code, result.output
    return result.output


def _cli_reviewed(*args: str) -> str:
    """Run *args*, then again with the review code docket asks for when the repository's commands
    need the operator's OK."""
    first = _RUNNER.invoke(app, list(args))
    if first.exit_code == 0:
        return first.output
    found = re.search(r"--accept ([0-9a-f]{16})", first.output)
    assert found, first.output
    return _cli(*args, "--accept", found.group(1))


def _init(root: Path) -> Iterator[Path]:
    code = root / "code"
    code.mkdir(parents=True)
    with use_home(Home(root / ".docket")):
        _cli("init", _PROJECT, str(code))
        yield code


@pytest.fixture
def home_a(tmp_path: Path) -> Iterator[Path]:
    yield from _init(tmp_path / "a")


def _export_with_verify(code: Path, command: str) -> Path:
    _cli("pod", "set", "verify", command, "--member", _IMPLEMENTER, "--pod", _PROJECT)
    exported = code / "exported"
    _cli("pod", "export", str(exported), "--pod", _PROJECT)
    return exported


def _verify_cmd() -> str:
    return _fleet.meta_get(_IMPLEMENTER, "verifyCmd", "")


def test_export_writes_the_verify_command_the_implementers_share(home_a: Path) -> None:
    exported = _export_with_verify(home_a, "true")

    manifest = yaml.safe_load((exported / "pod.yaml").read_text(encoding="utf-8"))
    assert manifest["verify"] == "true"


def test_a_fresh_home_gets_the_verify_command_from_the_repository_and_audits_it(
    tmp_path: Path,
) -> None:
    repository = tmp_path / "b" / "code"
    repository.mkdir(parents=True)
    with use_home(Home(tmp_path / "a" / ".docket")):
        code_a = tmp_path / "a" / "code"
        code_a.mkdir(parents=True)
        _cli("init", _PROJECT, str(code_a))
        _cli("pod", "set", "verify", "make check", "--member", _IMPLEMENTER, "--pod", _PROJECT)
        _cli("pod", "export", str(repository / ".docket"), "--pod", _PROJECT)

    with use_home(Home(tmp_path / "b" / ".docket")):
        _cli_reviewed("init", _PROJECT, str(repository))

        assert _verify_cmd() == "make check"
        audit = current_home().audit_log.read_text(encoding="utf-8")
        assert "pod.set-verify" in audit
        assert f"member={_IMPLEMENTER} cmd='make check'" in audit
        tools = (current_home().workspace_dir(_IMPLEMENTER) / "TOOLS.md").read_text("utf-8")
        assert "`make check`" in tools


def test_update_sets_the_verify_command_on_a_pod_that_has_none(home_a: Path) -> None:
    directory = home_a / "team"
    directory.mkdir()
    (directory / "pod.yaml").write_text('kind: pod\nname: demo\nverify: "true"\n', encoding="utf-8")

    _cli_reviewed("pod", "update", str(directory), "--pod", _PROJECT)

    assert _verify_cmd() == "true"
    assert f"member={_IMPLEMENTER} cmd='true'" in current_home().audit_log.read_text("utf-8")


def test_validate_and_update_refuse_a_verify_the_setter_refuses(home_a: Path) -> None:
    directory = home_a / "team"
    directory.mkdir()
    (directory / "pod.yaml").write_text(
        'kind: pod\nname: demo\nverify: "make\\ncheck"\n', encoding="utf-8"
    )

    validated = _cli("pod", "validate", str(directory), code=1)
    updated = _RUNNER.invoke(app, ["pod", "update", str(directory), "--pod", _PROJECT])

    assert "verify" in validated and "newline" in validated
    assert updated.exit_code == 1 and "verify" in updated.output
    assert _verify_cmd() == ""


def test_an_exported_pod_applied_back_unchanged_has_no_drift(home_a: Path) -> None:
    exported = _export_with_verify(home_a, "true")

    _cli_reviewed("pod", "update", str(exported), "--pod", _PROJECT)
    shown = _cli("pod", "show", _IMPLEMENTER, "--pod", _PROJECT, "--json")

    assert '"drift": "no"' in shown
    again = _cli("pod", "update", str(exported), "--pod", _PROJECT, "--dry-run", "--json")
    assert '"action": "add"' not in again and '"action": "replace"' not in again


def test_export_says_so_when_the_implementers_differ(home_a: Path) -> None:
    _cli("pod", "add", "implementer", "--pod", _PROJECT)
    members = [
        m for m in ("demo-implementer", "demo-implementer-2") if _fleet.meta_get(m, "role", "")
    ]
    assert len(members) == 2, members
    _cli("pod", "set", "verify", "true", "--member", members[0], "--pod", _PROJECT)
    _cli("pod", "set", "verify", "false", "--member", members[1], "--pod", _PROJECT)

    result = _RUNNER.invoke(app, ["pod", "export", str(home_a / "out"), "--pod", _PROJECT])

    assert result.exit_code == 0
    assert "different verify commands" in result.stderr
    manifest = yaml.safe_load((home_a / "out" / "pod.yaml").read_text(encoding="utf-8"))
    assert "verify" not in manifest


def test_one_update_of_a_directory_re_renders_the_members(home_a: Path) -> None:
    prompt = home_a / ".docket" / "prompts" / "identity" / "implementer.md"
    prompt.parent.mkdir(parents=True)
    prompt.write_text(
        "---\nkind: prompt\nname: implementer\nversion: 1.2.0\nlayer: identity\n"
        "for: implementer\n---\n# SOUL.md\n\nEDITED-IDENTITY-MARKER\n",
        encoding="utf-8",
    )

    _cli("pod", "update", str(home_a / ".docket"), "--pod", _PROJECT)

    soul = (current_home().workspace_dir(_IMPLEMENTER) / "SOUL.md").read_text(encoding="utf-8")
    assert "EDITED-IDENTITY-MARKER" in soul
