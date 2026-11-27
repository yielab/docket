"""The interaction contract: confirm, emit_json, next_step."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import typer

from docket.interfaces.cli.commands import contract as _contract
from docket.interfaces.cli.commands.target import TargetError

SUBJECT = "docket.interfaces.cli.commands.contract"


@pytest.fixture
def no_tty(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(_contract, "is_tty", lambda: False)


def test_confirm_off_tty_refuses_naming_yes(
    no_tty: None, capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(typer.Exit) as exc:
        _contract.confirm("delete pod x", yes=False)
    assert exc.value.exit_code == 1
    assert "--yes" in capsys.readouterr().err


def test_confirm_off_tty_with_typed_name_names_the_confirm_flag(
    no_tty: None, capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(typer.Exit) as exc:
        _contract.confirm("delete pod x", yes=False, typed="x")
    assert exc.value.exit_code == 1
    assert "--confirm x" in capsys.readouterr().err


def test_confirm_with_yes_returns_without_prompting(no_tty: None) -> None:
    assert _contract.confirm("delete pod x", yes=True) is True


def test_confirm_on_tty_reads_the_typed_name(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(_contract, "is_tty", lambda: True)
    monkeypatch.setattr("builtins.input", lambda _prompt="": "x")
    assert _contract.confirm("delete pod x", yes=False, typed="x") is True
    monkeypatch.setattr("builtins.input", lambda _prompt="": "y")
    assert _contract.confirm("delete pod x", yes=False, typed="x") is False


def test_emit_json_is_plain_json(capsys: pytest.CaptureFixture[str]) -> None:
    _contract.emit_json({"a": [1, 2], "b": "x"})
    assert json.loads(capsys.readouterr().out) == {"a": [1, 2], "b": "x"}


def test_next_step_prints_one_line_on_stderr_unless_silenced(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv("DOCKET_NO_HINTS", raising=False)
    _contract.next_step("docket status")
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.strip().endswith("Next: docket status")
    assert len(captured.err.strip().splitlines()) == 1
    monkeypatch.setenv("DOCKET_NO_HINTS", "1")
    _contract.next_step("docket status")
    assert capsys.readouterr().err == ""


def test_resolve_pod_here_reads_the_process_environment_and_cwd(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("DOCKET_POD", raising=False)
    assert _contract.resolve_pod_here("explicit") == "explicit"
    monkeypatch.setenv("DOCKET_POD", " from-env ")
    assert _contract.resolve_pod_here(None) == "from-env"
    monkeypatch.delenv("DOCKET_POD")
    with pytest.raises(TargetError):
        _contract.resolve_pod_here(None)


def test_require_pod_refuses_with_exit_1_naming_what_was_looked_for(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("DOCKET_POD", raising=False)
    assert _contract.require_pod("explicit") == "explicit"
    with pytest.raises(typer.Exit) as exc:
        _contract.require_pod(None)
    assert exc.value.exit_code == 1
    assert "--pod" in capsys.readouterr().err


def _typing(monkeypatch: pytest.MonkeyPatch, reply: object, *, tty: bool = True) -> None:
    def read(_prompt: str = "") -> str:
        if isinstance(reply, BaseException):
            raise reply
        return str(reply)

    monkeypatch.setattr(_contract, "is_tty", lambda: tty)
    monkeypatch.setattr("builtins.input", read)


@pytest.mark.parametrize(
    ("reply", "default", "expected"),
    [
        ("", True, True),
        ("", False, False),
        ("y", False, True),
        ("YES", False, True),
        ("n", True, False),
        ("maybe", True, False),
        (EOFError(), True, False),
        (KeyboardInterrupt(), True, False),
    ],
)
def test_ask_takes_the_default_on_enter_and_no_on_a_closed_prompt(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    reply: object,
    default: bool,
    expected: bool,
) -> None:
    _typing(monkeypatch, reply)
    assert _contract.ask("Open it?", default=default) is expected
    assert capsys.readouterr().out == ("\n" if isinstance(reply, BaseException) else "")


def test_ask_off_a_terminal_returns_the_default_without_reading(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _typing(monkeypatch, EOFError(), tty=False)
    assert _contract.ask("Open it?", default=True) is True
    assert _contract.ask("Open it?", default=False) is False


@pytest.mark.parametrize("error", [EOFError(), KeyboardInterrupt()])
def test_confirm_treats_a_closed_prompt_as_a_refusal(
    monkeypatch: pytest.MonkeyPatch, error: BaseException
) -> None:
    _typing(monkeypatch, error)
    assert _contract.confirm("delete pod x", yes=False) is False
    assert _contract.confirm("delete pod x", yes=False, typed="x") is False
