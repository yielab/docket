"""A `taskFolder: own` pod: each task gets an empty folder, rooted there, removed when it ends.

Drives real ``dispatch_pod`` claims on a pod that works in a folder, with a scripted runner and a
jail host that answers yes (no tool runs here: the jailed tool calls are in
``tests/integration/sandbox/test_task_folder_jail.py``).
"""

from __future__ import annotations

import os
import stat
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest
from tests.support.approvals import answer_question
from tests.support.cli import invoke_pod
from tests.support.fakes import FakeJail
from tests.support.home import record_isolation_off, record_isolation_on
from tests.support.pods import build_pod, spec
from tests.support.pods import seed_empty_home as _seed_empty_home

from docket.agent import ports as _rd
from docket.hops.application import compose as _compose
from docket.hops.application import sweep as _sweep
from docket.kernel.home import current_home
from docket.kernel.ports import SandboxAvailability
from docket.tasks.application import queue as _queue
from docket.tasks.application import worktree_prune as _prune
from docket.tasks.application.repository import TaskRepository
from docket.tasks.domain.state import Status
from docket.tasks.domain.task import TaskRecord
from docket.teams import fleet as _fleet

SUBJECT = "docket.teams.workspace.worktree"

_ONE_STEP = "name: one\nsteps:\n  - plan: lead\n  - act: operator\n"
_ASKS = "name: asks\nsteps:\n  - act: operator\n  - ask:\n      input:\n        from: act\n"


class _Runner:
    """Each hop notes its root and what the root held, then writes a file there."""

    def __init__(self, ok: bool = True) -> None:
        self.ok = ok
        self.roots: list[tuple[str, str, list[str]]] = []

    def __call__(
        self,
        agent_id: str,
        session_key: str,
        message: str,
        timeout: int,
        env: dict[str, str] | None = None,
    ) -> _rd.TurnResult:
        root = (env or {}).get(_rd.PIPELINE_WORKTREE_ENV, "")
        role = agent_id.rsplit("-", 1)[-1]
        self.roots.append((role, root, sorted(os.listdir(root)) if root else []))
        if root:
            (Path(root) / f"{role}.txt").write_text("work\n")
        return _rd.TurnResult(self.ok, "done" if self.ok else "", {})


@contextmanager
def _folder_pod(tmp_path: Path, fake_jail: FakeJail, *, jail: bool = True) -> Iterator[Path]:
    """A folder pod `folk` with `taskFolder: own`; the jail runs when *jail*. Yields its shared folder."""
    with _seed_empty_home(tmp_path) as home:
        shared = tmp_path / "shared"
        shared.mkdir()
        build_pod("folk", ("lead", "operator"), work_dir=str(shared), blueprint_name="operate")
        if jail:
            fake_jail.availability = SandboxAvailability(backend="landlock", docker=False)
            record_isolation_on(home)
        else:
            record_isolation_off(home)
        _fleet.meta_set("folk-lead", "taskFolder", "own")
        yield shared


def _tasks_dir() -> Path:
    return current_home().workspace_dir("folk-lead") / "tasks"


def test_each_task_runs_every_hop_in_its_own_empty_folder_and_loses_it_when_done(
    tmp_path: Path, fake_jail: FakeJail
) -> None:
    with _folder_pod(tmp_path, fake_jail) as shared:
        (shared / "keep.txt").write_text("shared\n")
        runner = _Runner()
        one = _queue.enqueue_task_once("folk", "first", channel="cli")[0]
        two = _queue.enqueue_task_once("folk", "second", channel="cli")[0]

        results = _sweep.dispatch_pod("folk", runner=runner, spec=spec(_ONE_STEP))

        assert [r.status for r in results] == ["done", "done"]
        by_task = {
            t.id: t for t in TaskRepository.for_pod("folk").list() if t.id in (one.id, two.id)
        }
        folders = {tid: _tasks_dir() / tid for tid in by_task}
        assert [(role, root) for role, root, _held in runner.roots] == [
            (role, str(folders[task_id]))
            for task_id in (one.id, two.id)
            for role in ("lead", "operator")
        ]
        assert [held for _role, _root, held in runner.roots] == [[], ["lead.txt"], [], ["lead.txt"]]
        for task_id, task in by_task.items():
            record = task.worktree
            assert record is not None and record.dir == str(folders[task_id])
            assert (record.branch, record.base_commit) == ("", "")
            assert record.pruned_at
            assert not folders[task_id].exists()
        assert sorted(p.name for p in shared.iterdir()) == ["keep.txt"]


def test_the_folder_is_private_and_not_a_git_worktree_while_the_task_runs(
    tmp_path: Path, fake_jail: FakeJail
) -> None:
    with _folder_pod(tmp_path, fake_jail):
        _queue.enqueue_task_once("folk", "parks", channel="cli")
        runner = _Runner()

        (result,) = _sweep.dispatch_pod("folk", runner=runner, spec=spec(_ASKS), max_tasks=1)

        folder = _tasks_dir() / result.task_id
        assert result.status == "waiting_input"
        assert stat.S_IMODE(folder.stat().st_mode) == 0o700
        assert sorted(os.listdir(folder)) == ["operator.txt"]


def test_a_parked_task_keeps_its_folder_and_loses_it_once_answered_and_done(
    tmp_path: Path, fake_jail: FakeJail
) -> None:
    with _folder_pod(tmp_path, fake_jail):
        task = _queue.enqueue_task_once("folk", "parks", channel="cli")[0]
        runner = _Runner()
        (parked,) = _sweep.dispatch_pod("folk", runner=runner, spec=spec(_ASKS), max_tasks=1)
        folder = _tasks_dir() / task.id
        assert parked.status == "waiting_input" and folder.is_dir()

        answer_question("folk", task.id, "accept", {"answer": "go"})
        (done,) = _sweep.dispatch_pod("folk", runner=runner, spec=spec(_ASKS), max_tasks=1)

        assert done.status == "done", done.reason
        assert not folder.exists()


def test_a_failed_task_loses_its_folder(tmp_path: Path, fake_jail: FakeJail) -> None:
    with _folder_pod(tmp_path, fake_jail):
        task = _queue.enqueue_task_once("folk", "fails", channel="cli")[0]

        (result,) = _sweep.dispatch_pod(
            "folk", runner=_Runner(ok=False), spec=spec(_ONE_STEP), max_tasks=1
        )

        assert result.status == "failed"
        assert not (_tasks_dir() / task.id).exists()


def test_a_retried_task_gets_a_new_empty_folder(tmp_path: Path, fake_jail: FakeJail) -> None:
    with _folder_pod(tmp_path, fake_jail):
        task = _queue.enqueue_task_once("folk", "fails once", channel="cli")[0]
        _sweep.dispatch_pod("folk", runner=_Runner(ok=False), spec=spec(_ONE_STEP), max_tasks=1)
        _queue.apply_transition("folk", task.id, Status.pending, retry=True)
        runner = _Runner()

        (result,) = _sweep.dispatch_pod("folk", runner=runner, spec=spec(_ONE_STEP), max_tasks=1)

        assert result.status == "done", result.reason
        assert [held for _role, _root, held in runner.roots] == [[], ["lead.txt"]]
        record = TaskRepository.for_pod("folk").get(task.id)
        assert record is not None and record.worktree is not None and record.worktree.pruned_at


def test_with_the_jail_off_the_claim_refuses_the_task_and_makes_no_folder(
    tmp_path: Path, fake_jail: FakeJail
) -> None:
    with _folder_pod(tmp_path, fake_jail, jail=False):
        task = _queue.enqueue_task_once("folk", "refused", channel="cli")[0]
        runner = _Runner()

        (result,) = _sweep.dispatch_pod("folk", runner=runner, spec=spec(_ONE_STEP), max_tasks=1)

        assert (result.status, result.failure_kind) == ("failed", "dispatch_refused")
        assert "taskFolder: own" in result.reason and "isolation" in result.reason
        assert runner.roots == []
        assert not _tasks_dir().exists() or not (_tasks_dir() / task.id).exists()
        record = TaskRepository.for_pod("folk").get(task.id)
        assert record is not None and record.worktree is None


def test_pod_check_exits_1_with_the_reason_while_the_jail_does_not_run(
    tmp_path: Path, fake_jail: FakeJail
) -> None:
    with _folder_pod(tmp_path, fake_jail, jail=False):
        result = invoke_pod(["check", "ls", "--pod", "folk"])

    assert result.exit_code == 1, result.output
    assert "taskFolder: own" in result.output and "isolation" in result.output


def test_pod_check_posture_also_names_the_refusal(tmp_path: Path, fake_jail: FakeJail) -> None:
    with _folder_pod(tmp_path, fake_jail, jail=False):
        result = invoke_pod(["check", "--posture", "--pod", "folk"])

    assert result.exit_code == 1, result.output
    assert "taskFolder: own" in result.output


def test_pod_check_passes_while_the_jail_runs(tmp_path: Path, fake_jail: FakeJail) -> None:
    with _folder_pod(tmp_path, fake_jail):
        result = invoke_pod(["check", "ls", "--pod", "folk"])

    assert result.exit_code == 0, result.output
    assert "taskFolder" not in result.output


def test_pod_set_refuses_own_on_a_pod_with_a_codebase(tmp_path: Path) -> None:
    with _seed_empty_home(tmp_path):
        build_pod("web", ("lead", "implementer"), codebase="/src/web")

        result = invoke_pod(["set", "taskFolder", "own", "--pod", "web"])

        assert result.exit_code == 1, result.output
        assert "taskFolder" in result.output and "codebase" in result.output
        assert _fleet.meta_get("web-lead", "taskFolder", "") == ""


class _LocksADirectory(_Runner):
    """A hop that leaves an unreadable subdirectory behind, which removal cannot finish."""

    def __call__(
        self,
        agent_id: str,
        session_key: str,
        message: str,
        timeout: int,
        env: dict[str, str] | None = None,
    ) -> _rd.TurnResult:
        result = super().__call__(agent_id, session_key, message, timeout, env)
        if agent_id.endswith("-operator"):
            locked = Path((env or {})[_rd.PIPELINE_WORKTREE_ENV]) / "locked"
            locked.mkdir()
            (locked / "inner.txt").write_text("stuck\n")
            locked.chmod(0)
        return result


@pytest.mark.skipif(os.geteuid() == 0, reason="root ignores directory permissions")
def test_prune_finishes_the_removal_of_a_finished_tasks_folder_without_force(
    tmp_path: Path, fake_jail: FakeJail
) -> None:
    with _folder_pod(tmp_path, fake_jail):
        task = _queue.enqueue_task_once("folk", "done", channel="cli")[0]
        _sweep.dispatch_pod("folk", runner=_LocksADirectory(), spec=spec(_ONE_STEP), max_tasks=1)
        folder = _tasks_dir() / task.id
        try:
            assert folder.is_dir(), "removal could not finish, so the folder is still there"
            left = TaskRepository.for_pod("folk").get(task.id)
            assert left is not None and left.worktree is not None and not left.worktree.pruned_at
            (stuck,) = _prune.prune_task_worktrees("folk")
            assert (stuck.action, folder.is_dir()) == ("kept", True)
        finally:
            (folder / "locked").chmod(0o700)

        (dry,) = _prune.prune_task_worktrees("folk", dry_run=True)
        assert (dry.action, folder.is_dir()) == ("would-remove", True)

        (entry,) = _prune.prune_task_worktrees("folk")

        assert (entry.task_id, entry.action) == (task.id, "removed")
        assert not folder.exists()
        record = TaskRepository.for_pod("folk").get(task.id)
        assert record is not None and record.worktree is not None and record.worktree.pruned_at


def test_prune_never_removes_a_folder_outside_the_leads_task_directory(
    tmp_path: Path, fake_jail: FakeJail
) -> None:
    with _folder_pod(tmp_path, fake_jail) as shared:
        task = _queue.enqueue_task_once("folk", "done", channel="cli")[0]
        _sweep.dispatch_pod("folk", runner=_Runner(), spec=spec(_ONE_STEP), max_tasks=1)
        (shared / "precious.txt").write_text("keep\n")

        def _point_at_shared(record: TaskRecord) -> bool:
            assert record.worktree is not None
            record.worktree.dir = str(shared)
            record.worktree.pruned_at = None
            return True

        TaskRepository.for_pod("folk").update_each(
            lambda r: r.id == task.id and _point_at_shared(r)
        )

        (entry,) = _prune.prune_task_worktrees("folk", force=True)

        assert entry.action == "kept"
        assert (shared / "precious.txt").read_text() == "keep\n"


def test_the_root_line_of_a_task_folder_says_it_is_the_tasks_own(
    tmp_path: Path, fake_jail: FakeJail
) -> None:
    with _folder_pod(tmp_path, fake_jail):
        task = _queue.enqueue_task_once("folk", "parks", channel="cli")[0]
        _sweep.dispatch_pod("folk", runner=_Runner(), spec=spec(_ASKS), max_tasks=1)
        record = TaskRepository.for_pod("folk").get(task.id)
        assert record is not None

        for role in ("lead", "operator"):
            message, _ = _compose._hop_message(record, role, [], project="folk")
            assert "this task's own folder" in message, role
            assert (
                "shared with no other task" in message and "removed when the task ends" in message
            )
            assert f"Working folder: {_tasks_dir() / task.id}" in message
            assert "the team's shared folder" not in message
