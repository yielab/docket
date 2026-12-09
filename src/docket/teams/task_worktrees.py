from __future__ import annotations

import shutil
from pathlib import Path

from docket.kernel.home import current_home
from docket.kernel.ports import git as _git
from docket.kernel.ports import jail as _jail
from docket.teams import pod as _pod

# Per-task git worktrees live under this directory of the Implementer's workspace.
TASK_WORKTREES_DIRNAME = "tasks"

# What a verify command or the agent's own interpreter leaves behind, hidden from the repository's
# ``info/exclude`` so a hop commit holds the work. Only names that are never source in any
# ecosystem: ``target/``, ``build/`` and ``dist/`` can be real work, so they stay out.
GENERATED_PATHS = (
    "__pycache__/",
    "*.py[cod]",
    ".pytest_cache/",
    ".mypy_cache/",
    ".ruff_cache/",
    "node_modules/",
    ".venv/",
)


def worktree_branch(project: str, task_id: str) -> str:
    """Branch name for a task's git worktree: ``docket/<project>/<task-id>``."""
    return f"docket/{project}/{task_id}"


def task_worktrees_dir(member_id: str) -> Path:
    """Where an Implementer's per-task worktrees live: ``<member workspace>/tasks``."""
    return current_home().projects_dir / member_id / TASK_WORKTREES_DIRNAME


def task_folders_dir(project: str) -> Path:
    """Where a ``taskFolder: own`` pod's per-task folders live: its Lead's ``tasks/`` directory."""
    return task_worktrees_dir(_pod.member_id(project, "lead"))


def provision_task_folder(project: str, task_id: str) -> dict[str, str]:
    """Make the empty folder ``tasks/<task_id>`` (mode 700) of the Lead of *project* and return the
    worktree record that names it: no branch and no base commit, because it is not a checkout."""
    folder = task_folders_dir(project) / task_id
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    folder.chmod(0o700)
    return {"dir": str(folder), "branch": "", "baseCommit": ""}


def remove_task_folder(tasks_dir: Path, directory: str) -> bool:
    """Delete the own folder *directory* of a task if it sits directly inside *tasks_dir*, and say
    whether it is gone (a subdirectory the task made unreadable can keep it)."""
    path = Path(directory)
    if not directory or path.resolve().parent != tasks_dir.resolve():
        return False
    shutil.rmtree(path, ignore_errors=True)
    return not path.exists()


def provision_task_worktree(
    member_id: str, project: str, task_id: str, codebase: str, base_ref: str = ""
) -> tuple[dict[str, str], str]:
    """Create ``tasks/<task_id>`` on a new task branch from ``base_ref`` (else HEAD). Returns
    ``({dir, branch, baseCommit[, baseRef]}, "")``, or ``({}, reason)`` for no worktree."""
    tail = "" if base_ref else " -- running in place"
    if not _git.git_is_repo(codebase):
        return {}, f"codebase '{codebase}' is not a git repo{tail}"
    branch = worktree_branch(project, task_id)
    wt_path = str(task_worktrees_dir(member_id) / task_id)
    if base_ref:
        ok, err = _git.git_worktree_add(codebase, wt_path, branch, start_point=base_ref)
    else:
        ok, err = _git.git_worktree_add(codebase, wt_path, branch)
    if not ok:
        return {}, f"git worktree add failed ({err}){tail}"
    base = _git.git_head_sha(wt_path) or ""
    record = {"dir": wt_path, "branch": branch, "baseCommit": base}
    if base_ref:
        record["baseRef"] = base_ref
    dirs = _jail.worktree_git_dirs(wt_path)
    if dirs is not None:
        record["gitDir"], record["commonDir"] = dirs
        _git.git_info_exclude(dirs[1], GENERATED_PATHS)
    return record, ""


def _teardown_worktree_branch(codebase: str, branch: str) -> str:
    """Delete *branch* if merged into the codebase's current branch; else return a one-line
    manual ``git branch -D`` note for the caller to print (this module never imports ``ui``)."""
    current = _git.git_current_branch(codebase)
    if current and _git.git_branch_merged(codebase, branch, current):
        ok, _err = _git.git_branch_delete(codebase, branch)
        if ok:
            return ""
    where = f" into {current!r}" if current else ""
    return (
        f"kept branch {branch!r} (not merged{where}) -- delete manually: "
        f"git branch -D {branch}  (run inside {codebase})"
    )
