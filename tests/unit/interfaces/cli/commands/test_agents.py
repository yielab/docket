"""`docket init` parses its arguments as Typer options and hands `run_init` one request."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path

import pytest
from tests.support.fakes import FakeProcess
from typer.testing import CliRunner

from docket.governance.audit import read_audit
from docket.interfaces.cli.app import app
from docket.interfaces.cli.commands import agents as _agents
from docket.interfaces.cli.commands import contract as _contract
from docket.kernel.home import Home, current_home, use_home
from docket.sandbox.launch import Launcher
from docket.teams import fleet as _fleet

SUBJECT = "docket.interfaces.cli.commands.agents"

runner = CliRunner()


@pytest.fixture
def requests(monkeypatch: pytest.MonkeyPatch) -> list[_agents.InitRequest]:
    seen: list[_agents.InitRequest] = []

    def fake_run_init(req: _agents.InitRequest) -> int:
        seen.append(req)
        return 0

    monkeypatch.setattr(_agents, "run_init", fake_run_init)
    return seen


class TestParsing:
    def test_no_arguments_is_the_empty_request(self, requests: list) -> None:
        assert runner.invoke(app, ["init"]).exit_code == 0
        assert requests == [_agents.InitRequest()]

    def test_positionals_are_name_then_location(self, requests: list) -> None:
        runner.invoke(app, ["init", "myapp", "/src/myapp"])
        assert requests[0].name == "myapp"
        assert requests[0].location == "/src/myapp"

    def test_workdir_is_the_location_under_a_folder_word(self, requests: list) -> None:
        assert (
            runner.invoke(app, ["init", "--blueprint", "operate", "--workdir", "/w"]).exit_code == 0
        )
        assert requests[0].location == "/w"

    def test_workdir_and_codebase_together_exit_2(self, requests: list) -> None:
        result = runner.invoke(app, ["init", "--workdir", "/w", "--codebase", "/c"])
        assert result.exit_code == 2 and requests == []

    def test_options_win_over_positionals(self, requests: list) -> None:
        runner.invoke(app, ["init", "pos", "/a", "--name", "Flag Name", "--codebase=/b"])
        assert (requests[0].name, requests[0].location) == ("Flag Name", "/b")

    def test_roster_blueprint_recipe_and_no_apply(self, requests: list) -> None:
        runner.invoke(
            app,
            [
                "init",
                "--pod",
                "full",
                "--with",
                "reviewer",
                "--blueprint",
                "operate",
                "--recipe",
                "tdd",
            ],
        )
        req = requests[0]
        assert (req.full, req.with_roles, req.blueprint, req.recipe) == (
            True,
            "reviewer",
            "operate",
            "tdd",
        )
        runner.invoke(app, ["init", "--no-apply"])
        assert requests[1].no_apply is True

    def test_from_is_the_declarative_path(self, requests: list) -> None:
        runner.invoke(app, ["init", "--from", "spec.yaml"])
        assert requests[0].from_file == "spec.yaml"


class TestUsageErrors:
    def test_an_undefined_option_exits_2_before_anything_runs(self, requests: list) -> None:
        result = runner.invoke(app, ["init", "--portfolio"])
        assert result.exit_code == 2
        assert "No such option" in result.output
        assert requests == []

    def test_pod_accepts_only_full(self, requests: list) -> None:
        result = runner.invoke(app, ["init", "--pod", "half"])
        assert result.exit_code == 2
        assert requests == []

    def test_from_excludes_every_other_option(self, requests: list) -> None:
        result = runner.invoke(app, ["init", "--from", "spec.yaml", "--name", "x"])
        assert result.exit_code == 2
        assert requests == []

    def test_a_third_positional_is_a_usage_error(self, requests: list) -> None:
        assert runner.invoke(app, ["init", "a", "/b", "c"]).exit_code == 2
        assert requests == []


class TestInitInstallsTheBaselinePolicies:
    """security-gates spec: on the first run `docket init` installs the shipped policy
    templates, so the `pre_input`/`pre_tool_call` screens are not no-ops in a fresh home."""

    def test_a_fresh_home_gets_the_shipped_policies(self, tmp_path: Path) -> None:

        home = tmp_path / "home"
        with use_home(Home(home)):
            code = tmp_path / "code"
            code.mkdir()
            (code / "README.md").write_text("# x\n")
            rc = _agents.run_init(_agents.InitRequest(name="demo", location=str(code)))
            assert rc == 0
            installed = sorted(p.name for p in current_home().policies_dir.glob("*.yaml"))
            assert "block-destructive.yaml" in installed or "block-destructive.json" in installed


class TestInitTurnsIsolationOnWhereTheMachineCanJail:
    """security-gates spec, Workspace isolation 3: with no recorded choice, `init` records on when
    a backend is detected, and leaves the home unrecorded (tools on the host) when none is."""

    def _init(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> str:
        code = tmp_path / "code"
        code.mkdir()
        assert _agents.run_init(_agents.InitRequest(name="demo", location=str(code))) == 0
        return capsys.readouterr().out

    def test_a_detected_backend_turns_it_on_and_audits(
        self,
        tmp_path: Path,
        capsys: pytest.CaptureFixture[str],
        bind_launcher: Callable[..., Launcher],
    ) -> None:
        with use_home(Home(tmp_path / "home")):
            bind_launcher(landlock=True, seatbelt=False)
            tail = self._init(tmp_path, capsys)
            assert _fleet.get_isolation_state() == "on"
            assert "sandbox on (landlock, network none)" in tail
            assert any(e.get("action") == "gates.isolate" for e in read_audit())

    def test_the_declarative_form_turns_it_on_the_same_way(
        self,
        tmp_path: Path,
        bind_launcher: Callable[..., Launcher],
    ) -> None:
        code = tmp_path / "code"
        code.mkdir()
        spec = tmp_path / "pod.json"
        spec.write_text(json.dumps({"id": "demo", "blueprint": "build", "codebase": str(code)}))
        with use_home(Home(tmp_path / "home")):
            bind_launcher(landlock=True, seatbelt=False)
            assert _agents.run_init(_agents.InitRequest(from_file=str(spec))) == 0
            assert _fleet.get_isolation_state() == "on"
            details = [e["detail"] for e in read_audit() if e.get("action") == "gates.isolate"]
            assert details == ["on (detected landlock)"]

    def test_no_backend_leaves_it_off_and_says_so(
        self,
        tmp_path: Path,
        capsys: pytest.CaptureFixture[str],
        bind_launcher: Callable[..., Launcher],
    ) -> None:
        with use_home(Home(tmp_path / "home")):
            bind_launcher(landlock=False, seatbelt=False)
            tail = self._init(tmp_path, capsys)
            assert _fleet.get_isolation_state() == "off (default)"
            assert "sandbox off" in tail

    def test_a_recorded_off_is_kept(
        self,
        tmp_path: Path,
        capsys: pytest.CaptureFixture[str],
        bind_launcher: Callable[..., Launcher],
    ) -> None:
        with use_home(Home(tmp_path / "home")):
            bind_launcher(landlock=True, seatbelt=False)
            _fleet.disable_workspace_isolation()
            tail = self._init(tmp_path, capsys)
            assert _fleet.get_isolation_state() == "off"
            assert "docket setup sandbox on" in tail


class TestInitDesktopOfferComesLast:
    """`init` turns isolation on before it asks anything, and an unanswered question is a no."""

    @pytest.fixture
    def terminal(self, monkeypatch: pytest.MonkeyPatch, fake_process: FakeProcess) -> None:
        monkeypatch.setattr(_contract, "is_tty", lambda: True)
        fake_process.desktop_notifications_available = lambda: True

    @pytest.mark.parametrize("ending", [EOFError, KeyboardInterrupt])
    def test_an_unanswered_offer_is_a_no_and_isolation_is_already_on(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        bind_launcher: Callable[..., Launcher],
        terminal: None,
        ending: type[BaseException],
    ) -> None:
        def unanswered(_prompt: str = "") -> str:
            raise ending

        monkeypatch.setattr("builtins.input", unanswered)
        with use_home(Home(tmp_path / "home")):
            bind_launcher(landlock=True, seatbelt=False)
            code = tmp_path / "code"
            code.mkdir()
            rc = _agents.run_init(_agents.InitRequest(name="demo", location=str(code)))
            out = capsys.readouterr().out
            assert rc == 0
            assert _fleet.get_isolation_state() == "on"
            assert "sandbox on (landlock, network none)" in out
            assert "Channel enabled" not in out

    def test_off_a_terminal_nothing_is_asked(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        bind_launcher: Callable[..., Launcher],
    ) -> None:
        def never(_prompt: str = "") -> str:
            raise AssertionError("asked off a terminal")

        monkeypatch.setattr("builtins.input", never)
        monkeypatch.setattr(_contract, "is_tty", lambda: False)
        with use_home(Home(tmp_path / "home")):
            bind_launcher(landlock=True, seatbelt=False)
            code = tmp_path / "code"
            code.mkdir()
            assert _agents.run_init(_agents.InitRequest(name="demo", location=str(code))) == 0
            assert "[Y/n]" not in capsys.readouterr().out

    def test_the_summary_is_a_header_and_a_table_of_members(
        self,
        tmp_path: Path,
        capsys: pytest.CaptureFixture[str],
        bind_launcher: Callable[..., Launcher],
    ) -> None:
        with use_home(Home(tmp_path / "home")):
            bind_launcher(landlock=True, seatbelt=False)
            code = tmp_path / "code"
            code.mkdir()
            assert _agents.run_init(_agents.InitRequest(name="demo", location=str(code))) == 0
            out = capsys.readouterr().out
            assert "docket · pod demo" in out or "docket - pod demo" in out
            assert "members!" not in out
            assert "(s)" not in out
            assert "MEMBER" in out and "ROLE" in out and "MODEL" in out
            assert "demo-lead" in out and "demo-implementer" in out
            assert "  - demo-lead" not in out
            assert "2 members" in out


def _repo(tmp_path: Path, step: str = "sh scripts/migrate.sh") -> Path:
    code = tmp_path / "code"
    (code / ".docket").mkdir(parents=True)
    (code / ".docket" / "pipeline.yaml").write_text(
        f"name: p\nsteps:\n  - migrate:\n      run: {step}\n"
    )
    return code


def _pod_exists() -> bool:
    return (current_home().projects_dir / "demo-lead").is_dir()


class TestInitSaysTheResultThenWhatNeedsYou:
    """cli-interface "docket init": one result line naming the sandbox, the team as a flow, the
    member table, the standing conditions, one note and the question last."""

    def _out(
        self,
        tmp_path: Path,
        capsys: pytest.CaptureFixture[str],
        bind_launcher: Callable[..., Launcher],
        *,
        landlock: bool = True,
    ) -> list[str]:
        with use_home(Home(tmp_path / "home")):
            bind_launcher(landlock=landlock, seatbelt=False)
            code = tmp_path / "code"
            code.mkdir()
            assert _agents.run_init(_agents.InitRequest(name="demo", location=str(code))) == 0
            return capsys.readouterr().out.splitlines()

    @staticmethod
    def _at(lines: list[str], text: str) -> int:
        hits = [i for i, ln in enumerate(lines) if text in ln]
        assert len(hits) == 1, (text, hits, lines)
        return hits[0]

    def test_the_zones_come_in_one_order_once_each(
        self,
        tmp_path: Path,
        capsys: pytest.CaptureFixture[str],
        bind_launcher: Callable[..., Launcher],
    ) -> None:
        lines = self._out(tmp_path, capsys, bind_launcher)

        order = [
            self._at(lines, "docket - pod demo"),
            self._at(lines, "Pod created"),
            self._at(lines, "lead -> implementer"),
            self._at(lines, "MEMBER"),
            self._at(lines, "No model endpoint"),
            self._at(lines, "next steps:"),
        ]
        assert order == sorted(order)
        assert "sandbox on (landlock, network none)" in lines[order[1]]
        assert lines[order[2]].strip() == "lead -> implementer -> (reviewer)"
        assert not [ln for ln in lines if ln.startswith(("This machine", "Sandbox", "Before"))]
        assert "Provisioning" not in "\n".join(lines)

    def test_at_most_three_lines_ask_for_attention(
        self,
        tmp_path: Path,
        capsys: pytest.CaptureFixture[str],
        bind_launcher: Callable[..., Launcher],
    ) -> None:
        lines = self._out(tmp_path, capsys, bind_launcher, landlock=False)

        flagged = [ln for ln in lines if ln.startswith(("x ", "! "))]
        assert 1 <= len(flagged) <= 3
        assert "sandbox off" in lines[self._at(lines, "Pod created")]


class TestInitAsksBeforeApplyingRepositoryCommands:
    """A repository's run-on-this-machine items need the operator's OK before init applies them."""

    @pytest.fixture(autouse=True)
    def _tty(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(_contract, "is_tty", lambda: False)

    def test_no_terminal_creates_nothing_and_prints_the_code(self, tmp_path: Path) -> None:
        result = runner.invoke(app, ["init", "demo", str(_repo(tmp_path))])
        assert result.exit_code == 2
        assert not _pod_exists()
        assert "sh scripts/migrate.sh" in result.output
        assert "docket init --accept " in result.output

    @pytest.mark.parametrize(
        ("gate", "label"),
        [
            ("verify: make check", 'verify command "build"'),
            ("gate: {external: ./ci.sh}", 'external gate "build"'),
        ],
    )
    def test_a_gate_command_alone_needs_the_code(
        self, tmp_path: Path, gate: str, label: str
    ) -> None:
        code = tmp_path / "code"
        (code / ".docket").mkdir(parents=True)
        (code / ".docket" / "pipeline.yaml").write_text(
            f"name: p\nsteps:\n  - build: implementer\n    {gate}\n"
        )
        result = runner.invoke(app, ["init", "demo", str(code)])
        assert result.exit_code == 2 and not _pod_exists()
        assert label in result.output and "docket init --accept " in result.output

    def test_accept_with_the_printed_code_creates_the_pod_and_audits(self, tmp_path: Path) -> None:
        from docket.governance.audit import read_audit

        code = _repo(tmp_path)
        out = runner.invoke(app, ["init", "demo", str(code), "--json"])
        review = __import__("json").loads(out.output)
        assert out.exit_code == 2 and review["status"] == "needs_review"
        ok = runner.invoke(app, ["init", "demo", str(code), "--accept", review["reviewCode"]])
        assert ok.exit_code == 0 and _pod_exists()
        assert any(e.get("action") == "repo.allow" for e in read_audit())

    def test_a_wrong_code_exits_2_without_printing_the_current_code(self, tmp_path: Path) -> None:
        code = _repo(tmp_path)
        first = __import__("json").loads(
            runner.invoke(app, ["init", "demo", str(code), "--json"]).output
        )
        result = runner.invoke(app, ["init", "demo", str(code), "--accept", "000000"])
        assert result.exit_code == 2 and not _pod_exists()
        assert first["reviewCode"] not in result.output
        assert "since review code 000000" in result.output

    def test_a_terminal_y_creates_the_pod_and_is_remembered_per_home(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake_process: FakeProcess
    ) -> None:
        monkeypatch.setattr(_contract, "is_tty", lambda: True)
        fake_process.desktop_notifications_available = lambda: False
        code = _repo(tmp_path)
        yes = runner.invoke(app, ["init", "demo", str(code)], input="y\n")
        assert yes.exit_code == 0 and _pod_exists()
        assert "Runs on this machine" in yes.output and "Adds to the team" in yes.output
        monkeypatch.setattr(_contract, "is_tty", lambda: False)
        import shutil

        shutil.rmtree(current_home().projects_dir / "demo-lead")
        shutil.rmtree(current_home().projects_dir / "demo-implementer", ignore_errors=True)
        current_home().fleet_file.unlink(missing_ok=True)
        again = runner.invoke(app, ["init", "demo", str(code)])
        assert again.exit_code == 0

        with use_home(Home(tmp_path / "second-home")):
            assert runner.invoke(app, ["init", "demo", str(code)]).exit_code == 2

    def test_a_terminal_n_creates_nothing(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        monkeypatch.setattr(_contract, "is_tty", lambda: True)
        result = runner.invoke(app, ["init", "demo", str(_repo(tmp_path))], input="n\n")
        assert result.exit_code == 2 and not _pod_exists()

    def test_a_shell_in_allow_commands_exits_2(self, tmp_path: Path) -> None:
        code = tmp_path / "code"
        (code / ".docket").mkdir(parents=True)
        (code / ".docket" / "pod.yaml").write_text(
            "kind: pod\nname: x\nsettings:\n  allowCommands: [bash]\n"
        )
        result = runner.invoke(app, ["init", "demo", str(code)])
        assert result.exit_code == 2 and not _pod_exists()
        assert "bash" in result.output and "make, npm" in result.output

    def test_a_shipped_recipe_by_name_never_asks(self, tmp_path: Path) -> None:
        code = tmp_path / "code"
        code.mkdir()
        result = runner.invoke(app, ["init", "demo", str(code), "--recipe", "tdd"])
        assert result.exit_code == 0 and _pod_exists()


def _teams_repo(tmp_path: Path) -> Path:
    code = tmp_path / "code"
    for team in ("a", "b"):
        (code / ".docket" / "teams" / team).mkdir(parents=True)
        (code / ".docket" / "teams" / team / "pod.yaml").write_text(
            f"kind: pod\nname: {team}\ndescription: team {team}\n"
        )
    return code


class TestInitInARepositoryWithTeams:
    """`.docket/teams/<pod>/` holds one team per pod; `init` picks one by name."""

    def test_the_named_team_is_applied_and_recorded(self, tmp_path: Path) -> None:
        from docket.teams import fleet as _fleet

        code = _teams_repo(tmp_path)
        result = runner.invoke(app, ["init", "--name", "a", "--codebase", str(code)])
        assert result.exit_code == 0, result.output
        source = _fleet.meta_get("a-lead", "configSource", "")
        assert source.endswith("teams/a")

    def test_no_name_exits_2_naming_the_teams(self, tmp_path: Path) -> None:
        code = _teams_repo(tmp_path)
        result = runner.invoke(app, ["init", "--codebase", str(code)])
        assert result.exit_code == 2
        assert "a, b" in result.output
        assert not (current_home().projects_dir / "code-lead").exists()
