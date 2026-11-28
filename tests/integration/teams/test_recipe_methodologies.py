"""The `tdd` methodology recipe (`templates/recipes/tdd/`) is a real, validated pipeline -- the
smallest shape that is the named practice (ADR 0013 section 2, "The recipe library"). See
pipeline-format.spec.md ("Short form", "Outcome routing", "Conditional steps and command steps")
and pod-blueprints.spec.md ("The recipe library").
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest
from tests.support.pods import build_pod
from tests.support.roles import ROLE_NAMES

import docket.kernel.templates as _templates
from docket.agent import ports as _rd
from docket.hops.application import executor as _executor
from docket.hops.application import steps as _steps
from docket.kernel.home import Home, use_home
from docket.pipeline.domain import gates as _gates
from docket.pipeline.domain import plan as _orch
from docket.pipeline.domain import spec as _pipeline
from docket.tasks.domain.task import TaskRecord, TaskResult
from docket.teams import fleet as _fleet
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
def _seed_fixture_pod(tmp_path: Path, project: str, codebase: str = "") -> Iterator[None]:
    """Same fixture-pod shape as ``tests/integration/test_recipes.py``'s own helper, kept as
    a local copy here since this module owns its own fixtures independent of that file."""
    import json

    home = tmp_path / ".docket"
    (home / "state" / "workspaces" / "projects").mkdir(parents=True)
    (home / "state" / "fleet.json").write_text(json.dumps({"agents": [], "bindings": []}))
    with use_home(Home(home)):
        build_pod(project, pod.DEFAULT_POD_ROLES, codebase=codebase or f"/src/{project}")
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


def test_tdd_pipeline_is_two_verified_implementer_steps_with_red_inverted() -> None:
    """``red`` and ``green`` are the Implementer under the pod's own verify command, no ``run``
    step; only ``red``'s ``on:`` inverts it (a failing check is the expected "red")."""
    text = (_recipe_dir("tdd") / "pipeline.yaml").read_text(encoding="utf-8")
    result = _pipeline.load_pipeline(text, roles=ROLE_NAMES)
    assert result.spec is not None, result.errors
    steps = result.spec.steps
    assert [s.id for s in steps] == ["red", "green"]
    assert [s.role for s in steps] == ["implementer", "implementer"]
    assert all(s.run is None for s in steps)
    assert all(
        isinstance(s.gate, _gates.MechanicalGate) and s.gate.command is None for s in steps
    ), "each step is gated on the pod's own verify command"
    assert steps[0].on == {"pass": "fail", "fail": "green"}
    assert steps[1].on is None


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


# ── tdd, dispatched: the pod's own verify command is the red check ────────────────

TDD_PROJECT = "fixture-tdd"


def _scripted_check(tmp_path: Path) -> tuple[str, Path]:
    """A verify command that is a shell script: it passes once ``fixed`` exists, as a test that
    fails until the change lands. Returns ``(command, marker)``."""
    marker = tmp_path / "fixed"
    script = tmp_path / "check.sh"
    script.write_text(f'#!/bin/sh\ntest -f "{marker}"\n', encoding="utf-8")
    return f"sh {script}", marker


class _TddRunner:
    """A fake model: the *n*-th implementer turn runs ``turns[n]`` (an action on the repository)."""

    def __init__(self, *turns: Callable[[], None]) -> None:
        self._turns = list(turns)
        self.calls = 0

    def __call__(
        self,
        member_id: str,
        session_id: str,
        message: str,
        timeout: int,
        env: dict[str, str] | None = None,
    ) -> _rd.TurnResult:
        if member_id.endswith("implementer"):
            if self.calls < len(self._turns):
                self._turns[self.calls]()
            self.calls += 1
        return _rd.TurnResult(ok=True, output="ok", raw={})


def _dispatch_tdd(tmp_path: Path, runner: _TddRunner, verify_cmd: str | None) -> TaskResult:
    """Apply the shipped recipe to a fixture pod, give its implementer *verify_cmd* (``None``
    leaves it unset) and dispatch one task through the pod's bound pipeline."""
    repo = tmp_path / "repo"
    repo.mkdir()
    with _seed_fixture_pod(tmp_path, TDD_PROJECT, str(repo)):
        _write.apply(_pod_apply.plan_apply(TDD_PROJECT, _recipe_dir("tdd")))
        if verify_cmd is not None:
            _fleet.meta_set(pod.member_id(TDD_PROJECT, "implementer"), "verifyCmd", verify_cmd)
        task = TaskRecord(id="t-tdd", description="add the behaviour")
        spec = _steps.effective_pipeline(TDD_PROJECT, None)  # the pipeline the apply bound
        return _executor.dispatch_task(TDD_PROJECT, task, runner=runner, spec=spec)


def test_tdd_a_red_hop_that_leaves_the_check_failing_goes_on_to_green(tmp_path: Path) -> None:
    command, marker = _scripted_check(tmp_path)
    runner = _TddRunner(lambda: None, marker.touch)  # red writes a test, green fixes the code
    result = _dispatch_tdd(tmp_path, runner, command)
    assert result.status == "done", result.reason
    assert [h.step_id for h in result.hops if h.role == "implementer"] == ["red", "green"]


def test_tdd_a_red_hop_that_leaves_the_check_passing_fails_the_task(tmp_path: Path) -> None:
    command, marker = _scripted_check(tmp_path)
    runner = _TddRunner(marker.touch)  # the new test passes before any change
    result = _dispatch_tdd(tmp_path, runner, command)
    assert result.status == "failed"
    assert result.reason == "step 'red' outcome PASS routed to fail"
    assert runner.calls == 1, "green never ran"


def test_tdd_a_pod_with_no_verify_command_fails_at_red_naming_it(tmp_path: Path) -> None:
    runner = _TddRunner()
    result = _dispatch_tdd(tmp_path, runner, None)
    assert result.status == "failed"
    assert result.reason == "verifyCmd required but not set"
    assert runner.calls == 1, "green never ran: a missing check never reads as red"
    assert [h.step_id for h in result.hops if h.role == "implementer"] == ["red"]
