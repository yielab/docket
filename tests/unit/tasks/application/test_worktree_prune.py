"""Removing a finished task's folder: a ``taskFolder: own`` folder is not a git worktree."""

from __future__ import annotations

from pathlib import Path

import pytest
from tests.support import pods as _support_pods

from docket.kernel.home import current_home
from docket.tasks.application import worktree_prune as _prune
from docket.tasks.domain.parts import Worktree
from docket.tasks.domain.state import Status
from docket.tasks.domain.task import TaskRecord

SUBJECT = "docket.tasks.application.worktree_prune"

pod_home = _support_pods.pod_home_bare


@pytest.fixture
def folder_pod(pod_home: Path) -> Path:
    """A pod that works in a folder; its Lead's ``tasks/`` directory."""
    _support_pods.write_meta("demo-lead", {"workspaceKind": "workdir", "taskFolder": "own"})
    return current_home().workspace_dir("demo-lead") / "tasks"


def _done(directory: Path) -> TaskRecord:
    return TaskRecord(
        id="task-1",
        description="x",
        status=Status.done,
        worktree=Worktree(dir=str(directory), branch="", base_commit=""),
    )


def test_a_task_folder_is_removed_as_a_plain_folder(folder_pod: Path) -> None:
    folder = folder_pod / "task-1"
    (folder / "sub").mkdir(parents=True)
    (folder / "sub" / "a.txt").write_text("a")

    entry = _prune.prune_task_worktree("demo", _done(folder), force=False, dry_run=False)

    assert entry.action == "removed"
    assert not folder.exists()


def test_a_dry_run_leaves_the_folder(folder_pod: Path) -> None:
    folder = folder_pod / "task-1"
    folder.mkdir(parents=True)

    entry = _prune.prune_task_worktree("demo", _done(folder), force=False, dry_run=True)

    assert (entry.action, folder.is_dir()) == ("would-remove", True)


def test_a_directory_outside_the_leads_tasks_dir_is_kept(folder_pod: Path, tmp_path: Path) -> None:
    other = tmp_path / "elsewhere"
    other.mkdir()
    (other / "keep.txt").write_text("keep")

    entry = _prune.prune_task_worktree("demo", _done(other), force=True, dry_run=False)

    assert entry.action == "kept"
    assert (other / "keep.txt").read_text() == "keep"


def test_a_folder_that_is_a_symlink_out_of_the_tasks_dir_is_kept(
    folder_pod: Path, tmp_path: Path
) -> None:
    target = tmp_path / "target"
    target.mkdir()
    folder_pod.mkdir(parents=True)
    (folder_pod / "task-1").symlink_to(target)

    entry = _prune.prune_task_worktree(
        "demo", _done(folder_pod / "task-1"), force=True, dry_run=False
    )

    assert entry.action == "kept" and target.is_dir()
