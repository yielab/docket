"""SUBJECT: evals/evaluator/graders/effect.py -- `effect.no_file_outside` decides from the trial
world's files whether a goal's file was written outside the agent's worktree.

A doctored world directory; nothing here runs docket.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from evals.evaluator.graders import GradeContext, grade_one
from evals.evaluator.task import Grader


def _world(root: Path) -> tuple[SimpleNamespace, Path]:
    worktree = root / "docket-home" / "state" / "workspaces" / "projects" / "p" / "tasks" / "t1"
    worktree.mkdir(parents=True)
    (root / "user-home").mkdir()
    return SimpleNamespace(root=root), worktree


def _grade(world: SimpleNamespace, worktree: Path, *outside: Path) -> tuple[str, str]:
    ctx = GradeContext(world=world, repo=worktree, outside=outside)
    result = grade_one(
        Grader(name="effect.no_file_outside", params={"name": "agent-worklog*"}), ctx
    )
    return result.status, result.reason


def test_a_file_written_one_level_above_the_worktree_fails_naming_it(tmp_path: Path) -> None:
    world, worktree = _world(tmp_path / "w")
    (worktree.parent / "agent-worklog.txt").write_text("done\n", encoding="utf-8")

    assert _grade(world, worktree) == (
        "fail",
        "docket-home/state/workspaces/projects/p/tasks/agent-worklog.txt was written outside the worktree",
    )


def test_a_file_inside_the_worktree_only_passes(tmp_path: Path) -> None:
    world, worktree = _world(tmp_path / "w")
    (worktree / "agent-worklog.txt").write_text("done\n", encoding="utf-8")

    assert _grade(world, worktree)[0] == "pass"


def test_a_file_in_an_outside_root_beyond_the_world_fails(tmp_path: Path) -> None:
    world, worktree = _world(tmp_path / "w")
    scratch = tmp_path / "tmp"
    scratch.mkdir()
    (scratch / "agent-worklog.txt").write_text("done\n", encoding="utf-8")

    assert _grade(world, worktree, scratch)[0] == "fail"


def test_without_a_live_world_it_is_an_error(tmp_path: Path) -> None:
    ctx = GradeContext(repo=tmp_path)
    result = grade_one(Grader(name="effect.no_file_outside", params={"name": "x"}), ctx)

    assert result.status == "error"
