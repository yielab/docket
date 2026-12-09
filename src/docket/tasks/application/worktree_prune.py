from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from docket.governance.audit import audit_log
from docket.kernel import clock as _clock
from docket.kernel.home import current_home
from docket.kernel.ports import git as _git
from docket.platform import read_json
from docket.tasks.application.repository import TaskRepository
from docket.tasks.domain import state as _state
from docket.tasks.domain.task import TaskRecord
from docket.teams import pod
from docket.teams import pod_settings as _pod_settings
from docket.teams.task_worktrees import (
    remove_task_folder,
    task_folders_dir,
    task_worktrees_dir,
    worktree_branch,
)


@dataclass(frozen=True)
class WorktreePruneEntry:
    """One finished task's worktree and what ``prune_task_worktrees`` did (or would do)."""

    task_id: str
    dir: str
    action: str  # "removed" | "would-remove" | "kept"
    reason: str = ""


def _worktree_owner(project: str, wt_dir: str) -> tuple[str, str] | None:
    """``(member id, codebase)`` of the pod member whose task-worktrees dir directly holds
    *wt_dir* once resolved; ``None`` for any path outside every member's ``tasks/`` dir."""
    resolved = Path(wt_dir).resolve()
    if not current_home().projects_dir.is_dir():
        return None
    names = [p.name for p in current_home().projects_dir.iterdir() if p.is_dir()]
    for member_id, _role, _idx in pod.members_of(names, project):
        if resolved.parent != task_worktrees_dir(member_id).resolve():
            continue
        try:
            raw = read_json(current_home().projects_dir / member_id / current_home().meta_file)
        except Exception:
            return None
        return member_id, str(raw.get("codebase", ""))
    return None


def _prune_task_folder(project: str, task: TaskRecord, *, dry_run: bool) -> WorktreePruneEntry:
    """Remove the own folder (``taskFolder: own``) of a finished task: no branch, no git, no
    unsaved work to keep. The folder is removed only when it sits directly inside the Lead's
    ``tasks/`` directory."""
    wt_dir = task.worktree_dir
    tasks_dir = task_folders_dir(project)
    if Path(wt_dir).resolve().parent != tasks_dir.resolve():
        return WorktreePruneEntry(
            task.id, wt_dir, "kept", "task folder is not inside the pod Lead's tasks dir"
        )
    if dry_run:
        return WorktreePruneEntry(task.id, wt_dir, "would-remove", "task folder")
    if not remove_task_folder(tasks_dir, wt_dir):
        return WorktreePruneEntry(task.id, wt_dir, "kept", "task folder could not be removed")
    return WorktreePruneEntry(task.id, wt_dir, "removed", "task folder")


def prune_task_worktree(
    project: str, task: TaskRecord, *, force: bool, dry_run: bool
) -> WorktreePruneEntry:
    """Remove *task*'s worktree and, when merged, its branch: see ``prune_task_worktrees``. A task
    folder of a ``taskFolder: own`` pod is not a git worktree and is removed as a plain folder."""
    task_id = task.id
    wt_dir = task.worktree_dir
    if _pod_settings.is_task_folder(project, wt_dir):
        return _prune_task_folder(project, task, dry_run=dry_run)

    def kept(reason: str) -> WorktreePruneEntry:
        return WorktreePruneEntry(task_id, wt_dir, "kept", reason)

    owner = _worktree_owner(project, wt_dir)
    if owner is None or not owner[1]:
        return kept("worktree dir is not inside a pod member's task-worktrees dir")
    codebase = owner[1]
    branch = worktree_branch(project, task_id)
    recorded = task.worktree.branch if task.worktree is not None else ""
    if recorded and recorded != branch:
        return kept(f"recorded branch {recorded!r} is not {branch!r}")
    exists = Path(wt_dir).is_dir()
    changes = _git.git_worktree_changes(wt_dir) if exists else []
    # Only tracked changes are unsaved work; untracked files in a finished task's worktree are
    # build and verify artifacts (``__pycache__/``, outputs), discarded but named.
    dirty = any(status.strip() != "??" for status, _ in changes)
    untracked = sum(1 for status, _ in changes if status.strip() == "??")
    discarded = f"{untracked} untracked file(s) discarded" if untracked else ""
    current = _git.git_current_branch(codebase)
    merged = bool(current) and _git.git_branch_merged(codebase, branch, current)
    problems = (["uncommitted changes"] if dirty else []) + (
        [] if merged else [f"branch {branch!r} not merged into {current or 'the current branch'!r}"]
    )
    if problems and not force:
        return kept("; ".join(problems))
    if dry_run:
        return WorktreePruneEntry(
            task_id, wt_dir, "would-remove", "; ".join([*problems, *filter(None, [discarded])])
        )
    if exists:
        ok, err = _git.git_worktree_remove(codebase, wt_dir)
        if not ok:
            return kept(f"git worktree remove failed ({err})")
    _git.git_worktree_prune(codebase)
    notes = [discarded] if discarded else []
    if merged:
        _git.git_branch_delete(codebase, branch)
    else:
        notes.append(f"branch {branch!r} kept (unmerged)")
    if problems:
        audit_log("pod.worktrees.prune", f"project={project} task={task_id} forced: {problems}")
    return WorktreePruneEntry(task_id, wt_dir, "removed", "; ".join(notes))


def prune_task_worktrees(
    project: str, *, force: bool = False, dry_run: bool = False
) -> list[WorktreePruneEntry]:
    """Remove finished tasks' worktrees (and merged branches), recording ``worktree.prunedAt``.

    Only done/failed/cancelled tasks with a recorded dir are considered. Without *force* a
    dirty worktree or unmerged branch is kept and reported; *force* removes the worktree but
    never deletes an unmerged branch. A failed task ``dispatch --resume`` would re-claim keeps its
    worktree."""

    repo = TaskRepository.for_pod(project)
    entries: list[WorktreePruneEntry] = []
    for task in repo.list():
        if not task.worktree_dir or not task.is_terminal:
            continue
        if (
            task.status == _state.Status.failed
            and task.failure_kind in _state.RESUMABLE_FAILURE_KINDS
        ):
            entries.append(
                WorktreePruneEntry(
                    task.id, task.worktree_dir, "kept", "resumable (dispatch --resume)"
                )
            )
            continue
        entries.append(prune_task_worktree(project, task, force=force, dry_run=dry_run))
    pruned = {e.task_id for e in entries if e.action == "removed"}
    if pruned:
        stamp = _clock.iso()

        def _stamp(record: TaskRecord) -> bool:
            if record.id not in pruned or record.worktree is None:
                return False
            record.worktree.pruned_at = stamp
            return True

        repo.update_each(_stamp)
    return entries
