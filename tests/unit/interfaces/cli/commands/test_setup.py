"""`docket setup` -- the first-run report, then only what is missing.

Piped, the report names the model endpoint and the command that fixes it and exits 1 without
writing anything; on a scripted terminal the flow calls the same functions the verbs call.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
from tests.support.fakes import FakeGit
from tests.support.home import home as _home
from typer.testing import CliRunner

from docket.interfaces.cli.app import app
from docket.interfaces.cli.commands import contract as _contract
from docket.interfaces.cli.commands import service_options as _service_options
from docket.interfaces.cli.commands import setup as _setup
from docket.kernel.home import Home, current_home
from docket.models.adapters import openai_http as _llm
from docket.models.application import probe as _probe

SUBJECT = "docket.interfaces.cli.commands.setup"

_runner = CliRunner()


def _files(home: Path) -> list[str]:
    return sorted(str(p.relative_to(home)) for p in home.rglob("*")) if home.exists() else []


def _reachable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(_llm, "probe_models", lambda *a, **k: _probe.ProbeResult(status=200))


def _ready_optionals(monkeypatch: pytest.MonkeyPatch) -> None:
    for name, label in (
        ("_notify_piece", "notifications"),
        ("_sandbox_piece", "sandbox"),
        ("_shell_piece", "shell completion"),
        ("_service_piece", "background service"),
    ):
        piece = _setup.Piece(label, True, "ok", "")
        monkeypatch.setattr(_setup, name, lambda piece=piece: piece)


class TestResolveVersion:
    """`docket --version` names the commit when it runs from a git checkout, so a source tree
    ahead of the last tag is told apart from the wheel that prints the same version."""

    def test_a_wheel_install_prints_the_bare_version(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(_setup, "_source_root", lambda: tmp_path)
        monkeypatch.setattr(_setup, "_package_version", lambda: "0.2.0b4")
        assert _setup._resolve_version() == "0.2.0b4"

    def test_a_git_checkout_appends_the_commit(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake_git: FakeGit
    ) -> None:
        (tmp_path / ".git").mkdir()
        monkeypatch.setattr(_setup, "_source_root", lambda: tmp_path)
        monkeypatch.setattr(_setup, "_package_version", lambda: "0.2.0b4")
        fake_git.git_head_sha = lambda cwd: "2359189412ab" + "0" * 28
        fake_git.git_worktree_changes = lambda cwd: []
        assert _setup._resolve_version() == "0.2.0b4 (git 23591894)"

    def test_uncommitted_changes_are_marked_dirty(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake_git: FakeGit
    ) -> None:
        (tmp_path / ".git").mkdir()
        monkeypatch.setattr(_setup, "_source_root", lambda: tmp_path)
        monkeypatch.setattr(_setup, "_package_version", lambda: "0.2.0b4")
        fake_git.git_head_sha = lambda cwd: "2359189412ab" + "0" * 28
        fake_git.git_worktree_changes = lambda cwd: [("M", "/x/a.py")]
        assert _setup._resolve_version() == "0.2.0b4 (git 23591894, dirty)"

    def test_a_checkout_without_git_on_the_path_prints_the_bare_version(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake_git: FakeGit
    ) -> None:
        (tmp_path / ".git").mkdir()
        monkeypatch.setattr(_setup, "_source_root", lambda: tmp_path)
        monkeypatch.setattr(_setup, "_package_version", lambda: "0.2.0b4")
        fake_git.git_head_sha = lambda cwd: None
        assert _setup._resolve_version() == "0.2.0b4"


class TestPipedReport:
    def test_fresh_home_names_the_provider_command_and_writes_nothing(self, tmp_path: Path) -> None:
        with _home(tmp_path) as home:
            before = _files(home)

            result = _runner.invoke(app, ["setup"])

            assert result.exit_code == 1
            assert "docket setup provider add" in result.stdout + result.stderr
            assert "x model endpoint" in result.stdout
            assert _files(home) == before

    def test_json_carries_the_report_and_the_same_exit_code(self, tmp_path: Path) -> None:
        with _home(tmp_path):
            result = _runner.invoke(app, ["setup", "--json"])

            payload = json.loads(result.stdout)
            assert result.exit_code == 1
            assert payload["ready"] is False
            assert payload["pieces"][0]["command"].startswith("docket setup provider add")

    def test_readiness_is_pure(self, tmp_path: Path) -> None:
        with _home(tmp_path) as home:
            before = _files(home)

            report = _setup.readiness()

            assert report.endpoint.ok is False
            assert report.endpoint.command
            assert _files(home) == before


class TestReportIsAChecklist:
    def test_the_missing_piece_leads_and_no_column_header_is_drawn(self, tmp_path: Path) -> None:
        with _home(tmp_path):
            result = _runner.invoke(app, ["setup"])

            rows = [ln for ln in result.stdout.splitlines() if ln.startswith(("x ", "ok ", "- "))]
            assert rows[0].startswith("x model endpoint")
            assert all(not ln.startswith("x ") for ln in rows[1:] if ln.startswith("ok "))
            assert "PIECE" not in result.stdout and "STATE" not in result.stdout

    def test_a_satisfied_piece_is_ok_after_the_missing_ones(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        with _home(tmp_path):
            _ready_optionals(monkeypatch)

            rows = _runner.invoke(app, ["setup"]).stdout.splitlines()

            marks = [ln.split()[0] for ln in rows if ln.startswith(("x ", "ok "))]
            assert marks == ["x", "ok", "ok", "ok", "ok"]

    def test_the_first_run_is_a_banner_and_a_later_run_a_header(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        with _home(tmp_path):
            _reachable(monkeypatch)
            _ready_optionals(monkeypatch)
            monkeypatch.setattr(_contract, "is_tty", lambda: True)

            first = _runner.invoke(app, ["setup"], input="local\n").stdout.splitlines()
            later = _runner.invoke(app, ["setup"]).stdout.splitlines()

            assert "docket setup" in first and "docket - setup" not in first
            assert "docket - setup" in later and "docket setup" not in later

    def test_piped_it_is_a_header_never_a_drawing(self, tmp_path: Path) -> None:
        with _home(tmp_path):
            lines = _runner.invoke(app, ["setup"]).stdout.splitlines()

            assert "docket - setup" in lines and "docket setup" not in lines

    def test_the_provider_question_names_three_and_points_at_the_list(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        with _home(tmp_path):
            monkeypatch.setattr(_contract, "is_tty", lambda: True)

            out = _runner.invoke(app, ["setup"], input="").stdout

            assert (
                "Provider [local] (also anthropic, openai; all: docket setup provider list):" in out
            )
            assert "Providers:" not in out


class TestScriptedTerminal:
    def test_answering_local_registers_the_provider_and_applies_the_preset(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        with _home(tmp_path) as home:
            _reachable(monkeypatch)
            _ready_optionals(monkeypatch)
            monkeypatch.setattr(_contract, "is_tty", lambda: True)

            result = _runner.invoke(app, ["setup"], input="local\n")

            assert result.exit_code == 0, result.stdout + result.stderr
            assert "ran: docket setup provider add local" in result.stdout
            assert "local" in json.loads(Home(home).providers_file.read_text())["providers"]
            assert Home(home).model_registry_file.is_file()
            assert "Ready" in result.stdout
            assert _setup.readiness().endpoint.ok

    def test_a_second_run_asks_nothing(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        with _home(tmp_path):
            _reachable(monkeypatch)
            _ready_optionals(monkeypatch)
            monkeypatch.setattr(_contract, "is_tty", lambda: True)
            assert _runner.invoke(app, ["setup"], input="local\n").exit_code == 0

            def _no_prompt(*_a: object, **_k: object) -> str:
                raise AssertionError("the second run asked a question")

            monkeypatch.setattr("builtins.input", _no_prompt)
            result = _runner.invoke(app, ["setup"])

            assert result.exit_code == 0
            assert "Ready" in result.stdout

    def test_leaving_the_first_question_ends_the_flow_with_the_reports_exit_code(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        with _home(tmp_path) as home:
            monkeypatch.setattr(_contract, "is_tty", lambda: True)

            result = _runner.invoke(app, ["setup"], input="")

            assert result.exit_code == 1
            assert "Aborted" not in result.stdout + result.stderr
            assert "docket setup provider add" in result.stdout + result.stderr
            assert not Home(home).providers_file.exists()

    def test_leaving_an_optional_question_still_ends_ready(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        with _home(tmp_path):
            _reachable(monkeypatch)
            monkeypatch.setattr(_contract, "is_tty", lambda: True)
            assert _runner.invoke(app, ["setup"], input="local\n").exit_code == 0

            result = _runner.invoke(app, ["setup"], input="")

            assert result.exit_code == 0
            assert "Aborted" not in result.stdout + result.stderr

    def test_an_unreachable_endpoint_ends_the_flow_with_exit_1(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        with _home(tmp_path) as home:
            monkeypatch.setattr(
                _llm,
                "probe_models",
                lambda *a, **k: _probe.ProbeResult(status=None, transport_error="refused"),
            )
            monkeypatch.setattr(_contract, "is_tty", lambda: True)

            result = _runner.invoke(app, ["setup"], input="local\n")

            assert result.exit_code == 1
            assert not Home(home).providers_file.exists()


class TestTelegramStep:
    def test_the_wizard_calls_the_one_step_connect(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The seam between the flow and ``setup notify``: one function, called with the chat
        and token the operator typed, and told not to send."""
        import getpass

        from docket.interfaces.cli.commands import setup_notify as _setup_notify

        with _home(tmp_path):
            calls: list[tuple[list[str], str | None, bool]] = []

            def _record(
                chats: list[str], token: str | None, *, test: bool
            ) -> _setup_notify.Written:
                calls.append((chats, token, test))
                return _setup_notify.Written(
                    secret="TELEGRAM_BOT_TOKEN", actors=chats, bindings=["a"]
                )

            monkeypatch.setattr(_setup_notify, "enable_telegram", _record)
            monkeypatch.setattr(_contract, "ask", lambda q, *, default: q == "Set up Telegram?")
            monkeypatch.setattr("builtins.input", lambda _p="": "42")
            monkeypatch.setattr(getpass, "getpass", lambda _p="": "t")
            report = _setup.Readiness(
                endpoint=_setup.Piece("model endpoint", True, "", ""),
                notify=_setup.Piece("notifications", False, "console only", "docket setup notify"),
            )

            _setup._ask_optional(report)

            assert calls == [(["42"], "t", False)]


class TestFix:
    def test_fix_runs_the_health_engine_with_repairs(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        with _home(tmp_path):
            from docket.interfaces.cli.commands import setup_check as _setup_check

            calls: list[bool] = []
            monkeypatch.setattr(
                _setup_check,
                "run_check",
                lambda json_out=False, do_fix=False: calls.append(do_fix) or 0,
            )

            result = _runner.invoke(app, ["setup", "--fix"])

            assert result.exit_code == 0
            assert calls == [True]
            assert (current_home().policies_dir).is_dir()

    def test_fix_json_keeps_stdout_a_single_json_document(self, tmp_path: Path) -> None:
        """The install line goes to stderr, so a fresh home's stdout parses as JSON."""
        with _home(tmp_path):
            result = _runner.invoke(app, ["setup", "--fix", "--json"])

            assert "healthy" in json.loads(result.stdout)
            assert "Installed" in result.stderr
            assert "Installed" not in result.stdout

    def test_fix_without_json_still_prints_the_install_line_on_stdout(self, tmp_path: Path) -> None:
        with _home(tmp_path):
            result = _runner.invoke(app, ["setup", "--fix"])

            assert "Installed" in result.stdout

    def test_the_fix_help_names_only_the_repairs_it_makes(self) -> None:
        output = _runner.invoke(app, ["setup", "--help"]).output
        text = " ".join(output.replace("│", " ").split())

        assert "baseline policies" in text and "dispatch ledger" in text
        assert "workspace files" not in text and "permissions" not in text


class TestServicePiece:
    """The background service is what is running, not what is installed."""

    def test_a_held_lock_is_running_with_its_pid_and_port(self, tmp_path: Path) -> None:
        import fcntl
        import os

        with _home(tmp_path) as home:
            state = home / "state"
            state.mkdir(parents=True, exist_ok=True)
            fd = os.open(state / "serve.pid", os.O_RDWR | os.O_CREAT, 0o600)
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                os.write(fd, f"{os.getpid()}\n7400\n".encode())

                piece = _setup._service_piece()

                assert piece == _setup.Piece(
                    "background service", True, f"running (pid {os.getpid()}, port 7400)", ""
                )
            finally:
                os.close(fd)

    def test_nothing_holding_the_lock_is_not_running_whatever_files_exist(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        with _home(tmp_path) as home:
            monkeypatch.setattr(Path, "home", lambda: tmp_path)
            unit = tmp_path / ".config" / "systemd" / "user" / "docket-serve.service"
            unit.parent.mkdir(parents=True)
            unit.write_text("[Service]\n")
            (home / "state").mkdir(parents=True, exist_ok=True)
            (home / "state" / "serve.pid").write_text(f"{os.getpid()}\n")

            piece = _setup._service_piece()

            assert piece == _setup.Piece("background service", False, "not running", "docket start")

    def test_saved_options_that_differ_from_the_defaults_end_the_reason(
        self, tmp_path: Path
    ) -> None:
        with _home(tmp_path):
            _service_options.save({"port": 7400, "telegram": True})

            piece = _setup._service_piece()

            assert piece == _setup.Piece(
                "background service",
                False,
                "not running; saved options: port 7400, telegram",
                "docket start",
            )

    def test_saved_options_equal_to_the_defaults_are_not_mentioned(self, tmp_path: Path) -> None:
        with _home(tmp_path):
            _service_options.save({"port": 7331, "interval": 30})

            assert _setup._service_piece().reason == "not running"

    def test_a_running_service_shows_the_saved_options_too(self, tmp_path: Path) -> None:
        import fcntl
        import os

        with _home(tmp_path) as home:
            state = home / "state"
            state.mkdir(parents=True, exist_ok=True)
            _service_options.save({"bind": "0.0.0.0"})
            fd = os.open(state / "serve.pid", os.O_RDWR | os.O_CREAT, 0o600)
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                os.write(fd, f"{os.getpid()}\n7400\n".encode())

                piece = _setup._service_piece()

                assert piece.ok is True
                assert piece.reason == (
                    f"running (pid {os.getpid()}, port 7400); saved options: bind 0.0.0.0"
                )
            finally:
                os.close(fd)

    def test_the_json_report_carries_the_same_piece_for_the_installer(self, tmp_path: Path) -> None:
        with _home(tmp_path):
            payload = json.loads(_runner.invoke(app, ["setup", "--json"]).stdout)

            (piece,) = [p for p in payload["pieces"] if p["name"] == "background service"]
            assert piece["ok"] is False and piece["command"] == "docket start"
