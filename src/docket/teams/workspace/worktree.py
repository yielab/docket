from __future__ import annotations

from typing import Any

from docket.kernel import handoff as _handoff
from docket.kernel.home import current_home
from docket.kernel.ports import git as _git
from docket.teams import fleet as _fleet
from docket.teams import network_posture as _network_posture
from docket.teams import pod as _pod
from docket.teams import pod_settings as _pod_settings
from docket.teams import task_worktrees as _task_worktrees
from docket.teams.models import WorkspaceKind
from docket.teams.workspace import prepare as _prepare

_CODEBASE_ONLY = "applies only to a pod with a codebase"


def trusted_worktree_dir(directory: str, git_dir: str, common_dir: str) -> str:
    """*directory*, the worktree recorded on a claimed task (``""`` when it runs in place), after
    telling host-side git the *git_dir* and *common_dir* docket recorded for it, so nothing the
    agent wrote at ``.git`` is ever read."""
    _git.trust_worktree(directory, git_dir, common_dir)
    return directory


def hop_diff_probe(
    member_id: str,
    role: str,
    *,
    task_id: str,
    description: str,
    objective: str | None,
    worktree_dir: str,
    base_commit: str,
    prior_diff: str = "",
) -> tuple[list[str], str | None, dict[str, Any] | None, str]:
    """``(files_changed, diff_ref, evidence, diff)`` for a hop of task *task_id*; the commit
    pinning the tree takes its subject from *objective*, else *description*. ``diff_ref`` and
    ``evidence`` are the Implementer's; a non-Implementer hop whose diff equals *prior_diff*
    changed nothing. *worktree_dir* is the task's worktree (``""`` in place), *base_commit* where
    it started. See pod-dispatch.spec.md, "Implementer diff producer" and "Hop evidence"."""
    implementer = role == "implementer"
    member_codebase = str(_fleet.meta_get(member_id, "codebase", "") or "")
    cwd = _pod.resolve_member_cwd(member_id, worktree_dir, member_codebase)
    if not _git.git_available() or not _git.git_is_repo(cwd):
        empty = {"commit": None, "baseCommit": None, "diffStat": None} if implementer else None
        return [], None, empty, ""
    files_changed = _git.git_changed_files(cwd)
    diff = _tree_diff(cwd) if files_changed else ""
    if not implementer:
        if not diff or diff == prior_diff:
            return [], None, None, ""
        if worktree_dir:
            _pin_hop_tree(cwd, task_id, description, role, objective=objective, in_worktree=True)
        return files_changed, None, None, diff
    diff_ref = _git.git_current_branch(cwd) or None
    commit = _pin_hop_tree(
        cwd, task_id, description, role, objective=objective, in_worktree=bool(worktree_dir)
    )
    if worktree_dir:
        base: str | None = base_commit or None
    else:
        base_branch = _git.git_current_branch(member_codebase or cwd) or None
        base = _git.git_merge_base(cwd, base_branch) if base_branch else None
    diff_stat = _git.git_diff_stat(cwd, base, commit) if base and commit else None
    evidence = {"commit": commit, "baseCommit": base, "diffStat": diff_stat}
    return files_changed, diff_ref, evidence, "" if diff == prior_diff else diff


def _tree_diff(cwd: str) -> str:
    """The tree's uncommitted tracked changes plus the content of its new files, capped at
    ``HANDOFF_DIFF_MAX_CHARS`` with a marker; ``""`` when git can say nothing."""
    limit = current_home().handoff_diff_max_chars
    text = (_git.git_diff(cwd, "HEAD") or "") + _git.git_new_files_text(cwd, limit)
    return _handoff.cap_diff(text, limit)


def _cut_at_word(text: str, limit: int) -> str:
    """*text* whole when it fits *limit*, else cut at the last space before the limit (at the
    limit itself when its first word is longer)."""
    if len(text) <= limit:
        return text
    head = text[:limit]
    if text[limit] == " ":
        return head.rstrip()
    cut = head.rfind(" ")
    return head[:cut].rstrip() if cut > 0 else head


def _pin_hop_tree(
    cwd: str,
    task_id: str,
    description: str,
    role: str,
    *,
    objective: str | None,
    in_worktree: bool,
) -> str | None:
    """Pin the tree a hop left in a commit and return its sha, ``None`` on failure: committed on
    the task branch in a task worktree, a branchless snapshot in place. An agent normally leaves
    its work uncommitted, and the task branch would then stay at its base commit."""
    text = (objective or "").strip() or description.strip()
    first_line = text.split("\n", 1)[0].strip()
    subject = _cut_at_word(first_line, 72) or f"docket task {task_id}"
    message = f"{subject}\n\ndocket task {task_id}, {role} hop"
    if in_worktree:
        return _git.git_commit_all(cwd, message)
    return _git.git_snapshot_commit(cwd, message)


def task_folder_refusal(project: str) -> str | None:
    """Why ``taskFolder: own`` cannot run for *project*, ``None`` when it can: it keeps one task's
    files from another's only under the jail, and with isolation off or no backend an allowlisted
    interpreter reads any path (pod-dispatch.spec.md "Task worktrees" 9c)."""
    if not _pod_settings.task_folder_is_own(project) or _network_posture.jail_enforces():
        return None
    return (
        f"pod {project!r} sets taskFolder: own, which keeps a task's folder from other tasks only "
        f"under the jail, and the jail is not running: isolation is off or no sandbox backend is "
        f"usable ({_network_posture.isolation_fix()})"
    )


def claim_task_folder(
    project: str, task_id: str
) -> tuple[dict[str, Any] | None, tuple[str, str] | None]:
    """``(worktree, refusal)`` for a claimed task of a pod that gives each task its own folder: the
    empty folder's record (made when it is missing, so a retried task starts clean), or the
    ``dispatch_refused`` refusal while the jail does not run and no folder is made."""
    reason = task_folder_refusal(project)
    if reason is not None:
        return None, ("dispatch_refused", reason)
    return _task_worktrees.provision_task_folder(project, task_id), None


def ensure_task_worktree(
    project: str, task_id: str, base_ref: str, prepare: str | None
) -> tuple[dict[str, Any] | None, tuple[str, str] | None]:
    """``(worktree, refusal)`` for a claimed task with no recorded worktree; the caller stores the
    record. *refusal* is ``(failure_kind, reason)`` (pod-dispatch.spec.md "Task worktrees" 4-4a,
    operator-api.spec.md "A task on a `workdir` pod")."""
    if _pod_settings.workspace_kind(project) == WorkspaceKind.workdir:
        folder = _pod_settings.in_a_folder(project)
        if base_ref:
            return None, ("base_ref", f"{folder}; baseRef {base_ref!r} {_CODEBASE_ONLY}")
        if prepare is not None and not _prepare.is_off(prepare):
            return None, ("prepare", f"{folder}; prepare {prepare!r} {_CODEBASE_ONLY}")
        if _pod_settings.task_folder_is_own(project):
            return claim_task_folder(project, task_id)
        return None, None
    implementer = _pod.member_id(project, "implementer")
    codebase = str(_fleet.meta_get(implementer, "codebase", "") or "")
    if not codebase:
        if base_ref:
            reason = (
                f"pod {project!r} has no Implementer with a codebase to make a task worktree "
                f"from; baseRef {base_ref!r} was not used"
            )
            return None, ("base_ref", reason)
        return None, None
    record, reason = _task_worktrees.provision_task_worktree(
        implementer, project, task_id, codebase, base_ref
    )
    if base_ref and not record:
        return None, ("base_ref", f"baseRef {base_ref!r} was not used: {reason}")
    stored: dict[str, Any] = (
        record if record else {"dir": "", "branch": "", "baseCommit": "", "fallbackReason": reason}
    )
    return stored, None
