"""The `tdd` methodology recipe (`templates/recipes/tdd/`) is a real, validated pipeline -- the
smallest shape that is the named practice (ADR 0013 section 2, "The recipe library"). See
pipeline-format.spec.md ("Short form", "Outcome routing", "Conditional steps and command steps")
and pod-blueprints.spec.md ("The recipe library").
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest
from tests.support.pods import build_pod
from tests.support.roles import ROLE_NAMES

import docket.kernel.templates as _templates
from docket.kernel.home import Home, use_home
from docket.pipeline.domain import plan as _orch
from docket.pipeline.domain import spec as _pipeline
from docket.teams import pod
from docket.teams import roles as _arch
from docket.teams.apply import plan as _pod_apply
from docket.teams.apply import write as _write

SUBJECT = "docket.teams.apply.plan"

RECIPES_DIR = _templates.RECIPES_DIR
RECIPE_NAMES = ("tdd",)


def _recipe_dir(name: str) -> Path:
    return RECIPES_DIR / name


@contextmanager
def _seed_fixture_pod(tmp_path: Path, project: str) -> Iterator[None]:
    """Same fixture-pod shape as ``tests/integration/test_recipes.py``'s own helper, kept as
    a local copy here since this module owns its own fixtures independent of that file."""
    import json

    home = tmp_path / ".docket"
    (home / "state" / "workspaces" / "projects").mkdir(parents=True)
    (home / "state" / "fleet.json").write_text(json.dumps({"agents": [], "bindings": []}))
    with use_home(Home(home)):
        build_pod(project, pod.DEFAULT_POD_ROLES, codebase=f"/src/{project}")
        yield


# ── Structural: every recipe validates on its own ────────────────────────────────


def test_every_methodology_recipe_has_its_three_files() -> None:
    for name in RECIPE_NAMES:
        d = _recipe_dir(name)
        assert (d / "pod.yaml").is_file(), d
        assert (d / "pipeline.yaml").is_file(), d
        assert (d / "README.md").is_file(), d


@pytest.mark.parametrize("name", RECIPE_NAMES)
def test_recipe_pipeline_validates(name: str) -> None:
    text = (_recipe_dir(name) / "pipeline.yaml").read_text(encoding="utf-8")
    assert _pipeline.load_pipeline(text, roles=ROLE_NAMES).errors == []


def test_tdd_check_red_routes_pass_to_fail_and_fail_to_green() -> None:
    """``check-red``'s ``on:`` map inverts ordinary pass/fail handling: an unexpectedly passing
    test fails the task outright; a failing one (the expected "red" state) continues to
    ``green``. Written in canonical form, since the short form drops a command step's ``on``."""
    text = (_recipe_dir("tdd") / "pipeline.yaml").read_text(encoding="utf-8")
    result = _pipeline.load_pipeline(text, roles=ROLE_NAMES)
    assert result.spec is not None, result.errors
    steps_by_id = {s.id: s for s in result.spec.steps}
    check_red = steps_by_id.get("check-red")
    assert check_red is not None, "the tdd README describes a 'check-red' step; none found"
    assert check_red.run == "python3 -m pytest -q"
    assert check_red.on == {"pass": "fail", "fail": "green"}


# ── plan_apply + apply on a lean fixture pod ──────────────────────────────────────


@pytest.mark.parametrize("name", RECIPE_NAMES)
def test_recipe_applies_cleanly_to_a_fixture_pod(name: str, tmp_path: Path) -> None:
    """``docket pod update <recipe>`` leaves every pipeline step resolvable on a lean pod
    (only the base ``lead``/``implementer`` roles)."""
    project = f"fixture-{name.replace('-', '_')}"
    with _seed_fixture_pod(tmp_path, project):
        recipe_dir = _recipe_dir(name)

        plan = _pod_apply.plan_apply(project, recipe_dir)
        _write.apply(plan)

        result = _pipeline.load_pipeline(
            (recipe_dir / "pipeline.yaml").read_text(encoding="utf-8"), roles=ROLE_NAMES
        )
        assert result.spec is not None, result.errors

        roster = pod.pod_full_roster(project)
        registry = _arch.load_registry(project)
        exec_plan = _orch.resolve_plan(result.spec, roster, registry=registry)

        skipped: list[str] = []
        for node in exec_plan.nodes:
            units = node.children if isinstance(node, _orch.PlannedGroup) else (node,)
            skipped.extend(u.step_id for u in units if u.skipped)
        assert skipped == [], f"recipe {name!r} leaves steps unresolvable: {skipped}"
