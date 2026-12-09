"""Age-based purge of a finished task's sessions and, when asked, its record and worktree."""

from __future__ import annotations

import dataclasses
import json
import subprocess
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import timedelta
from pathlib import Path
from urllib.parse import quote

import pytest
from tests.support.http import get
from tests.support.pods import seed_pod_at_codebase
from tests.support.tasks import claims_gone_stale, put_tasks, stored_task
from tests.support.tasks import task as _make_task
from typer.testing import CliRunner

from docket.agent import session as _session
from docket.agent.ports import ChatMessage
from docket.interfaces.cli.app import app
from docket.interfaces.http import server as _server
from docket.kernel import clock as _clock
from docket.kernel.home import current_home, use_home
from docket.kernel.ids import step_session_key
from docket.kernel.threads import ContextHTTPServer
from docket.tasks.application.repository import TaskRepository
from docket.teams import pod as _pod
from docket.teams import task_worktrees

SUBJECT = "docket.tasks.application.retention"

PROJECT = "demo"
TOKEN = "retention-token"
_runner = CliRunner()


def _ago(days: int) -> str:
    return (_clock.now() - timedelta(days=days)).isoformat()


def _git(path: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(path), *args], check=True, capture_output=True, text=True)


@pytest.fixture()
def repo(tmp_path: Path) -> Path:
    path = tmp_path / "repo"
    path.mkdir()
    subprocess.run(["git", "init", "-b", "main", str(path)], check=True, capture_output=True)
    _git(path, "config", "user.email", "t@t.test")
    _git(path, "config", "user.name", "T")
    (path / "a.txt").write_text("a\n")
    _git(path, "add", ".")
    _git(path, "commit", "-m", "init")
    return path


@pytest.fixture()
def pod(tmp_path: Path, repo: Path) -> Iterator[None]:
    with seed_pod_at_codebase(tmp_path, repo):
        yield


@contextmanager
def _keeping_tasks_for(days: int | None) -> Iterator[None]:
    with use_home(dataclasses.replace(current_home(), task_retention_days=days)):
        yield


def _seed_session(task_id: str, step: str = "implement") -> Path:
    key = step_session_key(_pod.member_id(PROJECT, "implementer"), PROJECT, task_id, step)
    _session.append_messages(key, [ChatMessage(role="user", content="what the customer said")])
    return current_home().sessions_dir / quote(key, safe="")


def _worktree(repo: Path, task_id: str) -> dict[str, str]:
    member = _pod.member_id(PROJECT, "implementer")
    record, reason = task_worktrees.provision_task_worktree(member, PROJECT, task_id, str(repo))
    assert reason == ""
    return record


@contextmanager
def _serving() -> Iterator[str]:
    class _Handler(_server._DocketHandler):
        serve_token = TOKEN

    srv = ContextHTTPServer(("127.0.0.1", 0), _Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


def _sweep() -> None:
    """One periodic sweep, and the pod sweeps it started run to their end."""
    _server._run_sweeps()
    assert _server._drain_sweeps()


class Aged:
    """A queue with a terminal task 31 days old, one just finished, and one still running."""

    def __init__(self, repo: Path) -> None:
        old_wt = _worktree(repo, "task-old")
        self.old = _make_task(id="task-old", status="done", completed_at=_ago(31), worktree=old_wt)
        self.recent = _make_task(id="task-recent", status="done", completed_at=_ago(1))
        self.live = _make_task(id="task-live", status="running", started_at=_ago(400))
        put_tasks(PROJECT, self.old, self.recent, self.live)
        self.old_session = _seed_session("task-old")
        self.old_other_step = _seed_session("task-old", "review")
        self.recent_session = _seed_session("task-recent")
        self.live_session = _seed_session("task-live")
        key = f"agent:{_pod.member_id(PROJECT, 'lead')}:{PROJECT}"
        _session.append_messages(key, [ChatMessage(role="user", content="a direct chat")])
        self.direct_session = current_home().sessions_dir / quote(key, safe="")
        self.old_worktree = Path(old_wt["dir"])


def _listed(base: str) -> set[str]:
    status, body = get(f"{base}/tasks/{PROJECT}", TOKEN)
    assert status == 200, body
    return {t["id"] for t in body["tasks"]}


def test_the_sweep_deletes_the_sessions_of_a_task_that_ended_past_the_window(
    pod: None, repo: Path
) -> None:
    """Only a terminal task's sessions go; its record stays, a live task's and a chat's stay."""
    with _keeping_tasks_for(None):
        aged = Aged(repo)

        _sweep()

        assert not aged.old_session.exists() and not aged.old_other_step.exists()
        assert aged.recent_session.exists() and aged.live_session.exists()
        assert aged.direct_session.exists()
        assert stored_task(PROJECT, "task-old").status == "done"
        assert aged.old_worktree.is_dir()


def test_a_live_task_keeps_its_session_at_any_age(pod: None, repo: Path) -> None:
    """A task that is not terminal is never purged, however long ago it started."""
    with _keeping_tasks_for(0):
        aged = Aged(repo)
        for status in ("waiting_approval", "waiting_input", "blocked"):
            record = _make_task(id=f"task-{status}", status=status, started_at=_ago(4000))
            TaskRepository.for_pod(PROJECT).add(record)
            assert _seed_session(record.id).exists()

        with claims_gone_stale(hours=3650 * 24):
            _sweep()

        assert aged.live_session.exists()
        assert stored_task(PROJECT, "task-live").status == "running"
        for status in ("waiting_approval", "waiting_input", "blocked"):
            assert _session._session_dir(
                step_session_key(
                    _pod.member_id(PROJECT, "implementer"), PROJECT, f"task-{status}", "implement"
                )
            ).exists()
            assert stored_task(PROJECT, f"task-{status}").status == status


def test_with_a_task_window_the_record_and_its_worktree_go_and_the_list_drops_it(
    pod: None, repo: Path
) -> None:
    """The sweep deletes a terminal task past TASK_RETENTION_DAYS, its worktree and sessions."""
    with _keeping_tasks_for(30), _serving() as base:
        aged = Aged(repo)
        assert _listed(base) == {"task-old", "task-recent", "task-live"}

        _sweep()

        assert _listed(base) == {"task-recent", "task-live"}
        assert TaskRepository.for_pod(PROJECT).get("task-old") is None
        assert not aged.old_worktree.exists()
        assert not aged.old_session.exists() and not aged.old_other_step.exists()
        assert aged.recent_session.exists() and aged.live_session.exists()


def test_without_a_task_window_the_record_stays_whatever_its_age(pod: None, repo: Path) -> None:
    """TASK_RETENTION_DAYS unset keeps every record and worktree."""
    with _keeping_tasks_for(None), _serving() as base:
        aged = Aged(repo)

        with claims_gone_stale(hours=3650 * 24):
            _sweep()

        assert _listed(base) == {"task-old", "task-recent", "task-live"}
        assert aged.old_worktree.is_dir()


def _prune(*extra: str) -> str:
    result = _runner.invoke(app, ["task", "prune", "--traces", "--pod", PROJECT, *extra])
    assert result.exit_code == 0, result.output
    return result.output


def test_prune_dry_run_reports_what_it_would_delete_and_deletes_nothing(
    pod: None, repo: Path
) -> None:
    """--dry-run names the same sessions and records a real run removes, and removes none."""
    with _keeping_tasks_for(30):
        aged = Aged(repo)

        dry = _prune("--dry-run")

        assert "Would delete 2 session(s) of finished tasks" in dry
        assert "Would remove 1 task record(s)" in dry
        assert aged.old_session.exists() and aged.old_other_step.exists()
        assert TaskRepository.for_pod(PROJECT).get("task-old") is not None
        assert aged.old_worktree.is_dir()

        real = _prune()

        assert "Deleted 2 session(s) of finished tasks" in real
        assert "Removed 1 task record(s)" in real
        assert TaskRepository.for_pod(PROJECT).get("task-old") is None
        assert not aged.old_worktree.exists()
        assert not aged.old_session.exists()
        assert aged.recent_session.exists() and aged.direct_session.exists()


def test_prune_without_a_task_window_keeps_records_and_says_so(pod: None, repo: Path) -> None:
    """With the setting unset the record line says it is kept; sessions still go."""
    with _keeping_tasks_for(None):
        aged = Aged(repo)

        out = _prune()

        assert "TASK_RETENTION_DAYS" in out
        assert TaskRepository.for_pod(PROJECT).get("task-old") is not None
        assert not aged.old_session.exists()


def test_the_task_list_file_is_valid_json_after_a_purge(pod: None, repo: Path) -> None:
    """The purge rewrites the queue through the store: the file still parses with the rest."""
    from docket.teams.settings import pod_task_list_path

    with _keeping_tasks_for(30):
        Aged(repo)

        _prune()

        doc = json.loads(pod_task_list_path(PROJECT).read_text())
        assert {t["id"] for t in doc["tasks"]} == {"task-recent", "task-live"}
