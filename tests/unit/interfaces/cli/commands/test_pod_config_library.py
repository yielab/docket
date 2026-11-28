"""`docket pod update|export|validate|plan|check|recipes|roles|policies`: the configuration half."""

from __future__ import annotations

import json
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest
from tests.support.cli import invoke_pod
from tests.support.home import record_isolation_off
from tests.support.pods import build_pod
from typer.testing import CliRunner

import docket.kernel.templates as _templates
from docket.governance import policy as _policy
from docket.interfaces.cli.commands import contract as _contract
from docket.interfaces.cli.commands import pod as _pod
from docket.interfaces.cli.commands import pod_config_library as _pod_config_library
from docket.kernel.home import Home, current_home, use_home
from docket.teams import pod as _pod_core
from docket.teams import roles as _arch
from docket.teams.apply import recipes as _recipes
from docket.teams.apply import review as _review

SUBJECT = "docket.interfaces.cli.commands.pod_config_library"

_runner = CliRunner()

_ROLE = "kind: role\nname: vetter\nscope: pod\nmodel: cheap\n"


def _put_role(path: Path) -> None:
    """Write the short-form role at *path* with the instructions file it names beside it."""
    path.write_text(_ROLE, encoding="utf-8")
    (path.parent / "vetter.md").write_text(
        "You vet things.\n\n## AGENTS\n\nVetting protocol.\n", encoding="utf-8"
    )


@contextmanager
def _seed_pod(tmp_path: Path, project: str = "demo") -> Iterator[Path]:
    home = tmp_path / ".docket"
    (home / "state" / "workspaces" / "projects").mkdir(parents=True)
    (home / "state" / "fleet.json").write_text(json.dumps({"agents": [], "bindings": []}))
    with use_home(Home(home)):
        record_isolation_off(home)
        build_pod(project, _pod.pod.DEFAULT_POD_ROLES, codebase=str(tmp_path / "code"))
        yield home


def _pod_run(*args: str):  # type: ignore[no-untyped-def]
    return invoke_pod(list(args))


def _summary(**overrides: object) -> _recipes.RecipeSummary:
    fields: dict[str, object] = {
        "roles": 0,
        "policies": 0,
        "plugins": 0,
        "skills": 0,
        "members": 0,
        "settings": 0,
        "pipeline": "",
        "description": "",
    }
    fields.update(overrides)
    return _recipes.RecipeSummary(**fields)  # type: ignore[arg-type]


class TestPodCheck:
    def test_a_push_to_production_is_not_allowed(self, tmp_path: Path) -> None:
        with _seed_pod(tmp_path):
            result = _pod_run(
                "check", "git push origin production", "--role", "implementer", "--pod", "demo"
            )
            assert result.exit_code == 0
            assert " result " in result.output
            assert " result  allow" not in result.output

    def test_a_read_only_command_is_allowed(self, tmp_path: Path) -> None:
        with _seed_pod(tmp_path):
            result = _pod_run("check", "git status", "--role", "implementer", "--pod", "demo")
            assert result.exit_code == 0
            assert "allow" in result.output

    def test_an_unknown_hook_is_a_usage_error(self, tmp_path: Path) -> None:
        with _seed_pod(tmp_path):
            result = _pod_run(
                "check", "x", "--role", "implementer", "--hook", "bogus", "--pod", "demo"
            )
            assert result.exit_code == 2

    def test_the_text_is_required(self, tmp_path: Path) -> None:
        with _seed_pod(tmp_path):
            assert _pod_run("check", "--pod", "demo").exit_code == 2


class TestPodApply:
    def test_a_role_file_lands_in_the_pods_roles_overlay(self, tmp_path: Path) -> None:
        with _seed_pod(tmp_path):
            role = tmp_path / "vetter.yaml"
            _put_role(role)
            result = _pod_run("update", str(role), "--pod", "demo")
            assert result.exit_code == 0
            assert (current_home().pod_config_dir("demo") / "roles" / "vetter.yaml").is_file()
            assert _arch.load_registry("demo").get("vetter") is not None

    def test_dry_run_writes_nothing(self, tmp_path: Path) -> None:
        with _seed_pod(tmp_path):
            role = tmp_path / "vetter.yaml"
            _put_role(role)
            result = _pod_run("update", str(role), "--pod", "demo", "--dry-run", "--json")
            assert json.loads(result.output)["items"][0]["action"] == "add"
            assert not (current_home().pod_config_dir("demo") / "roles").exists()

    @pytest.mark.parametrize(
        ("name", "text", "key"),
        [
            (
                "old-role.yaml",
                "kind: role\nname: old\nmodelClass: cheap\nsoulTemplate: x\n",
                "model",
            ),
            (
                "old-policy.yaml",
                "kind: policy\nname: old\napplies_to: ['*']\nthen: block\n",
                "appliesTo",
            ),
        ],
    )
    def test_a_canonical_role_or_policy_file_exits_2_naming_the_short_form_key(
        self, tmp_path: Path, name: str, text: str, key: str
    ) -> None:
        with _seed_pod(tmp_path):
            path = tmp_path / name
            path.write_text(text, encoding="utf-8")

            result = _pod_run("update", str(path), "--pod", "demo")

            assert result.exit_code == 2
            assert f"`{key}`" in result.output

    def test_a_canonical_file_inside_a_directory_exits_2(self, tmp_path: Path) -> None:
        with _seed_pod(tmp_path):
            directory = tmp_path / "recipe"
            (directory / "roles").mkdir(parents=True)
            (directory / "roles" / "old.yaml").write_text(
                "kind: role\nname: old\nmodelClass: cheap\n", encoding="utf-8"
            )

            result = _pod_run("update", str(directory), "--pod", "demo", "--dry-run")

            assert result.exit_code == 2
            assert "replace `modelClass` with `model`" in result.output

    def test_a_pod_yaml_with_a_rework_setting_and_a_pipeline_exits_2(self, tmp_path: Path) -> None:
        with _seed_pod(tmp_path):
            directory = tmp_path / "recipe"
            directory.mkdir()
            (directory / "pod.yaml").write_text(
                "kind: pod\nname: x\nsettings:\n  maxReworkCycles: 2\n", encoding="utf-8"
            )
            (directory / "pipeline.yaml").write_text(
                "kind: pipeline\nname: p\nsteps:\n  - plan: lead\n", encoding="utf-8"
            )

            result = _pod_run("update", str(directory), "--pod", "demo", "--dry-run")

            assert result.exit_code == 2
            assert "on: {<label>: {goto: <step>, max: <n>}}" in result.output

    def test_a_document_that_is_not_a_role_or_policy_is_refused(self, tmp_path: Path) -> None:
        with _seed_pod(tmp_path):
            pipeline = tmp_path / "pipeline.yaml"
            pipeline.write_text("kind: pipeline\nname: p\nsteps:\n  - a: lead\n")
            assert _pod_run("update", str(pipeline), "--pod", "demo").exit_code == 1

    def test_a_policy_file_is_copied_into_the_pod(self, tmp_path: Path) -> None:
        with _seed_pod(tmp_path):
            source = sorted(_templates.POLICY_TEMPLATES_DIR.glob("*.yaml"))[0]
            result = _pod_run("update", str(source), "--pod", "demo")
            assert result.exit_code == 0
            assert (current_home().pod_config_dir("demo") / "policies" / source.name).is_file()

    def test_a_directory_is_planned_and_json_names_the_items(self, tmp_path: Path) -> None:
        with _seed_pod(tmp_path):
            directory = tmp_path / "recipe"
            (directory / "roles").mkdir(parents=True)
            _put_role(directory / "roles" / "vetter.yaml")
            result = _pod_run("update", str(directory), "--pod", "demo", "--dry-run", "--json")
            assert result.exit_code == 0
            assert [i["kind"] for i in json.loads(result.output)["items"]] == ["role"]

    def test_no_argument_resyncs_and_an_in_sync_pod_is_a_no_op(self, tmp_path: Path) -> None:
        with _seed_pod(tmp_path):
            result = _pod_run("update", "--pod", "demo")
            assert result.exit_code == 0
            assert "in sync" in result.output

    def test_json_needs_something_to_apply(self, tmp_path: Path) -> None:
        with _seed_pod(tmp_path):
            assert _pod_run("update", "--pod", "demo", "--json").exit_code == 1


class TestPodUpdateRenameAndReview:
    """`pod apply` is gone; `pod update` asks before a repository's commands are installed."""

    def _repo(self, tmp_path: Path) -> Path:
        code = tmp_path / "code"
        (code / ".docket").mkdir(parents=True)
        (code / ".docket" / "pipeline.yaml").write_text(
            "name: p\nsteps:\n  - migrate:\n      run: make migrate\n"
        )
        return code

    def test_apply_is_an_unknown_verb(self, tmp_path: Path) -> None:
        with _seed_pod(tmp_path):
            result = _pod_run("apply", "--pod", "demo")
            assert result.exit_code == 2

    def test_off_a_terminal_a_repository_command_exits_2_and_installs_nothing(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:

        with _seed_pod(tmp_path):
            monkeypatch.setattr(_contract, "is_tty", lambda: False)
            code = self._repo(tmp_path)
            result = _pod_run("update", str(code / ".docket"), "--pod", "demo")
            assert result.exit_code == 2
            assert (
                "make migrate" in result.output and "docket pod update --accept " in result.output
            )
            assert not _pod_core.bound_pipeline_path("demo").exists()

    def test_accept_with_the_printed_code_installs_and_remembers(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from docket.governance import review as _rr

        with _seed_pod(tmp_path):
            monkeypatch.setattr(_contract, "is_tty", lambda: False)
            code = self._repo(tmp_path)
            items = _review.classify_directory(code / ".docket").runs
            wrong = _pod_run("update", str(code / ".docket"), "--pod", "demo", "--accept", "0" * 16)
            assert wrong.exit_code == 2
            ok = _pod_run(
                "update",
                str(code / ".docket"),
                "--pod",
                "demo",
                "--accept",
                _rr.review_code(items, code),
            )
            assert ok.exit_code == 0
            assert _pod_core.bound_pipeline_path("demo").is_file()
            assert _rr.is_reviewed(code, "demo", items)

    def test_a_dry_run_asks_nothing_and_writes_nothing(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:

        with _seed_pod(tmp_path):
            monkeypatch.setattr(_contract, "is_tty", lambda: False)
            code = self._repo(tmp_path)
            result = _pod_run("update", str(code / ".docket"), "--pod", "demo", "--dry-run")
            assert result.exit_code == 0
            assert not _pod_core.bound_pipeline_path("demo").exists()


class TestPodExport:
    def test_export_writes_the_pods_scope_and_refuses_a_non_empty_directory(
        self, tmp_path: Path
    ) -> None:
        with _seed_pod(tmp_path):
            target = tmp_path / "out"
            assert _pod_run("export", str(target), "--pod", "demo").exit_code == 0
            assert (target / "pod.yaml").is_file()
            assert _pod_run("export", str(target), "--pod", "demo").exit_code == 1
            assert _pod_run("export", str(target), "--pod", "demo", "--force").exit_code == 0

    def test_a_pod_is_required_off_a_registered_codebase(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        with _seed_pod(tmp_path):
            monkeypatch.chdir(tmp_path)
            monkeypatch.delenv("DOCKET_POD", raising=False)
            assert _pod_run("export", str(tmp_path / "o")).exit_code == 1


class TestPodValidate:
    def test_an_invalid_role_exits_one_and_prints_the_message(self, tmp_path: Path) -> None:
        (tmp_path / "roles").mkdir()
        (tmp_path / "roles" / "bad.yaml").write_text("kind: banana\nname: x\n", encoding="utf-8")
        _put_role(tmp_path / "roles" / "good.yaml")
        result = _pod_run("validate", str(tmp_path))
        assert result.exit_code == 1
        assert "bad.yaml" in result.output
        assert result.output.index("bad.yaml") < result.output.index("good.yaml")

    def test_one_file_is_validated_by_its_own_kind(self, tmp_path: Path) -> None:
        good = tmp_path / "role.yaml"
        _put_role(good)
        assert _pod_run("validate", str(good)).exit_code == 0

    def test_a_pipeline_step_naming_an_unknown_provider_is_invalid(self, tmp_path: Path) -> None:
        pipeline = tmp_path / "pipeline.yaml"
        pipeline.write_text("kind: pipeline\nname: p\nsteps:\n  - a: lead\n    model: nope/x\n")
        assert _pod_run("validate", str(pipeline)).exit_code == 1

    def test_a_missing_path_is_a_failure(self, tmp_path: Path) -> None:
        assert _pod_run("validate", str(tmp_path / "nope")).exit_code == 1


class TestPodPlan:
    def test_the_default_plan_lists_the_pods_hops(self, tmp_path: Path) -> None:
        with _seed_pod(tmp_path):
            result = _pod_run("plan", "--pod", "demo")
            assert result.exit_code == 0
            assert "implementer" in result.output

    def test_an_invalid_pipeline_file_is_refused(self, tmp_path: Path) -> None:
        with _seed_pod(tmp_path):
            bad = tmp_path / "p.yaml"
            bad.write_text("kind: pipeline\nname: p\nsteps: []\n")
            assert _pod_run("plan", "--pod", "demo", "--pipeline", str(bad)).exit_code == 1


class TestLibraries:
    def test_recipes_lists_and_shows_json(self, tmp_path: Path) -> None:
        with _seed_pod(tmp_path):
            servers = current_home().user_recipes_dir / "toolbox" / "mcp-servers"
            servers.mkdir(parents=True)
            for name in ("ast-grep", "language-intel"):
                (servers / f"{name}.yaml").write_text(
                    f"kind: mcp-server\nname: {name}\ncommand: {name}\naccess: read\n",
                    encoding="utf-8",
                )
            (current_home().user_recipes_dir / "toolbox" / "pod.yaml").write_text(
                "kind: pod\nname: toolbox\n", encoding="utf-8"
            )
            listed = json.loads(_pod_run("recipes", "--json").output)
            assert any(r["name"] == "toolbox" for r in listed)
            shown = json.loads(_pod_run("recipes", "toolbox", "--json").output)
            assert "unjailed_mcp_servers" not in shown
            assert shown["mcp_servers"] == ["ast-grep", "language-intel"]

    def test_recipe_json_carries_the_exporters_a_recipe_names(self, tmp_path: Path) -> None:
        (tmp_path / "pod.yaml").write_text(
            "kind: pod\nname: shipper\nexporters: [langfuse]\n", encoding="utf-8"
        )
        shown = json.loads(_pod_run("recipes", str(tmp_path), "--json").output)
        assert shown["exporters"] == ["langfuse"]
        listed = json.loads(_pod_run("recipes", "--json").output)
        assert all(isinstance(r["exporters"], list) for r in listed)

    def test_an_unknown_recipe_fails(self) -> None:
        assert _pod_run("recipes", "no-such-recipe").exit_code == 1

    def test_roles_list_and_show(self) -> None:
        rows = json.loads(_pod_run("roles", "--json").output)
        assert {"lead", "implementer"} <= {r["name"] for r in rows}
        shown = json.loads(_pod_run("roles", "reviewer", "--json").output)
        assert shown["source"] and shown["name"] == "reviewer"
        assert _pod_run("roles", "nonexistent").exit_code == 1

    def test_policies_list_show_and_plugins(self, tmp_path: Path) -> None:
        with _seed_pod(tmp_path):
            _policy.install_policies()
            rows = json.loads(_pod_run("policies", "--json", "--pod", "demo").output)
            assert "block-destructive" in {r["id"] for r in rows}
            shown = json.loads(_pod_run("policies", "block-destructive").output)
            assert shown["id"] == "block-destructive"
            both = json.loads(_pod_run("policies", "--json", "--plugins").output)
            assert set(both) == {"policies", "plugins"}
            assert _pod_run("policies", "nope").exit_code == 1
            assert _pod_run("policies", "block-destructive", "--plugins").exit_code == 2


class TestRecipeRows:
    def test_brings_joins_only_the_parts_present(self) -> None:
        assert _pod_config_library._brings(_summary()) == "nothing"
        assert (
            _pod_config_library._brings(_summary(roles=2, mcp_servers=("a",)))
            == "roles+mcp-servers"
        )
        assert (
            _pod_config_library._brings(
                _summary(pipelines=("capture",), records=("entries",), routines=("weekly",))
            )
            == "pipelines+records+routines"
        )


class TestLibraryTables:
    """The three library lists are `ui` tables: whole cells, one column grid, no `print(`."""

    def test_every_recipe_row_starts_its_brings_cell_in_the_header_column(
        self, tmp_path: Path
    ) -> None:
        with _seed_pod(tmp_path):
            long_name = current_home().user_recipes_dir / "a-recipe-with-a-long-name"
            long_name.mkdir(parents=True)
            (long_name / "pod.yaml").write_text(
                "kind: pod\nname: a-recipe-with-a-long-name\n", encoding="utf-8"
            )
            names = [r["name"] for r in json.loads(_pod_run("recipes", "--json").output)]
            assert max(len(n) for n in names) >= 22
            lines = _pod_run("recipes").output.splitlines()
            header = next(ln for ln in lines if ln.lstrip().startswith("NAME"))
            column = header.index("BRINGS")
            for name in names:
                row = next(ln for ln in lines if ln.lstrip().startswith(name + " "))
                assert row[column - 1] == " " and row[column] != " ", row

    def test_recipes_of_one_scope_say_it_once_and_drop_the_column(self) -> None:
        out = _pod_run("recipes").output
        assert "docket - recipes" in out
        assert "SCOPE" not in out
        assert "shipped recipes" in out and "docket pod recipes <name>" in out

    def test_recipes_of_two_scopes_keep_the_scope_column(self, tmp_path: Path) -> None:
        with _seed_pod(tmp_path):
            mine = current_home().user_recipes_dir / "mine"
            mine.mkdir(parents=True)
            (mine / "pod.yaml").write_text("kind: pod\nname: mine\n", encoding="utf-8")
            out = _pod_run("recipes").output
        assert "SCOPE" in out and "operator" in out

    def test_a_brings_cell_is_comma_separated_words(self) -> None:
        assert (
            _pod_config_library._brings_cell(_summary(roles=1, policies=1, members=1))
            == "roles, policies, members"
        )

    def test_a_role_description_is_whole(self) -> None:
        out = _pod_run("roles").output
        full = {r["name"]: r["description"] for r in json.loads(_pod_run("roles", "--json").output)}
        assert "Built-in:" not in out and "Starter library:" not in out
        assert "docket pod roles <name>" in out
        assert " ".join(full["reviewer"].split()) in " ".join(out.split())

    def test_a_policy_action_and_description_are_whole(self, tmp_path: Path) -> None:
        with _seed_pod(tmp_path):
            _policy.install_policies()
            out = _pod_run("policies", "--pod", "demo").output
            rows = json.loads(_pod_run("policies", "--json", "--pod", "demo").output)
        flat = " ".join(out.split())
        assert "docket - policies" in out
        for row in rows:
            assert row["id"] in flat and row["action"] in flat
            assert " ".join(row["description"].split()) in flat


class TestPodExportIntoTeams:
    def test_export_writes_the_pods_team_dir_and_leaves_siblings(self, tmp_path: Path) -> None:
        with _seed_pod(tmp_path):
            code = tmp_path / "code"
            sibling = code / ".docket" / "teams" / "b"
            sibling.mkdir(parents=True)
            (sibling / "pod.yaml").write_text("kind: pod\nname: b\n")
            before = (sibling / "pod.yaml").read_bytes()
            assert _pod_run("export", "--pod", "demo").exit_code == 0
            assert (code / ".docket" / "teams" / "demo" / "pod.yaml").is_file()
            assert not (code / ".docket" / "pod.yaml").exists()
            assert sorted(p.name for p in sibling.iterdir()) == ["pod.yaml"]
            assert (sibling / "pod.yaml").read_bytes() == before


def test_a_skipped_default_setting_says_why_on_its_plan_line(tmp_path: Path) -> None:
    with _seed_pod(tmp_path):
        recipe = tmp_path / "recipe"
        recipe.mkdir()
        (recipe / "pod.yaml").write_text("kind: pod\nname: x\nsettings:\n  approvalMode: wait\n")
        result = _pod_run("update", str(recipe), "--pod", "demo", "--dry-run")
        assert "[skip] setting: approvalMode (already the default)" in result.output
