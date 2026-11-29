"""A task's worktree hides what a run generates: the hop commit holds the work, not ``*.pyc``.

Real ``git`` against a temporary repository with no ``.gitignore``; no model endpoint.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from tests.support.git import git as _git

from docket.kernel.ports import git as _ports_git
from docket.teams import task_worktrees as _task_worktrees

SUBJECT = "docket.teams.task_worktrees"


def _repo(path: Path) -> None:
    path.mkdir(parents=True)
    subprocess.run(["git", "init", "-b", "main", str(path)], check=True, capture_output=True)
    _git(path, "config", "user.email", "t@t.test")
    _git(path, "config", "user.name", "T")
    (path / "pkg").mkdir()
    (path / "pkg" / "m.py").write_text("x = 1\n")
    _git(path, "add", ".")
    _git(path, "commit", "-m", "init")


def _exclude_lines(repo: Path) -> list[str]:
    return (repo / ".git" / "info" / "exclude").read_text().splitlines()


def test_the_hop_commit_leaves_out_generated_paths(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    _repo(repo)
    record, reason = _task_worktrees.provision_task_worktree("p-implementer", "p", "t1", str(repo))
    assert reason == ""
    wt = Path(record["dir"])

    (wt / "pkg" / "__pycache__").mkdir()
    (wt / "pkg" / "__pycache__" / "m.cpython-311.pyc").write_bytes(b"\0")
    (wt / ".pytest_cache").mkdir()
    (wt / ".pytest_cache" / "README.md").write_text("cache\n")
    (wt / "pkg" / "m.py").write_text("x = 2\n")

    assert ".pyc" not in _git(wt, "status", "--porcelain", "-uall")
    sha = _ports_git.git_commit_all(str(wt), "work")
    assert sha is not None
    committed = _git(wt, "show", "--name-only", "--format=", sha).splitlines()
    assert committed == ["pkg/m.py"]


def test_a_tracked_file_under_a_listed_name_is_still_committed(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    _repo(repo)
    (repo / "node_modules").mkdir()
    (repo / "node_modules" / "kept.js").write_text("1\n")
    _git(repo, "add", "-f", ".")
    _git(repo, "commit", "-m", "track it")
    record, _ = _task_worktrees.provision_task_worktree("p-implementer", "p", "t1", str(repo))
    wt = Path(record["dir"])

    (wt / "node_modules" / "kept.js").write_text("2\n")
    sha = _ports_git.git_commit_all(str(wt), "work")

    assert _git(wt, "show", "--name-only", "--format=", str(sha)).splitlines() == [
        "node_modules/kept.js"
    ]


def test_a_second_worktree_does_not_repeat_a_pattern(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    _repo(repo)
    _task_worktrees.provision_task_worktree("p-implementer", "p", "t1", str(repo))
    first = _exclude_lines(repo)
    _task_worktrees.provision_task_worktree("p-implementer", "p", "t2", str(repo))

    assert "__pycache__/" in first
    assert _exclude_lines(repo) == first
    assert len(first) == len(set(first))
