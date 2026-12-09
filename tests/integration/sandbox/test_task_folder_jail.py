"""A `taskFolder: own` pod under the real jail: one task's folder is unreachable from another's.

Two tasks of one folder pod run through the real driver with a scripted model. The first parks
with its folder holding a note; the second tries to read the note, and the pod's shared folder,
with the built-in file tool and with a jailed command.
"""

from __future__ import annotations

import dataclasses
import os
from collections.abc import Callable
from pathlib import Path

import pytest
from tests.support.approvals import answer_question
from tests.support.cli import invoke_pod
from tests.support.home import record_isolation_on
from tests.support.model_server import FakeModel, Reply, Request, call, register_lab_provider, say
from tests.support.pods import build_pod, spec
from tests.support.pods import seed_empty_home as _seed_empty_home

from docket.agent import ports as _rd
from docket.hops.application import sweep as _sweep
from docket.hops.application.driver import DocketDriver
from docket.kernel.home import current_home, use_home
from docket.sandbox import landlock
from docket.tasks.application import queue as _queue
from docket.tasks.application.repository import TaskRepository
from docket.teams import fleet as _fleet

SUBJECT = "docket.hops.application.driver"

pytestmark = pytest.mark.skipif(not landlock.landlock_available(), reason="Landlock not available")

_PIPELINE = """\
name: folders
steps:
  - act: operator
  - ask:
      input:
        from: act
"""

_SECRET = "shared-folder-secret"
_NOTE = "customer A private note"
# What each denial says: the file tools name the roots, the command gate refuses a private control
# path, and the jail itself answers "Permission denied" to a path the classifier cannot see.
_DENIALS = {
    "r-other": "outside the allowed roots",
    "b-other": "REFUSED",
    "b-rel": "Permission denied",
    "r-shared": "outside the allowed roots",
    "b-shared": "Permission denied",
}


class _Probe:
    """The real driver, noting what each hop's folder held when the hop began."""

    def __init__(self) -> None:
        self.driver = DocketDriver()
        self.at_start: dict[str, list[str]] = {}

    def __call__(
        self,
        agent_id: str,
        session_key: str,
        message: str,
        timeout: int,
        env: dict[str, str] | None = None,
    ) -> _rd.TurnResult:
        root = (env or {}).get(_rd.PIPELINE_WORKTREE_ENV, "")
        if root:
            self.at_start[root] = sorted(os.listdir(root))
        return self.driver.run_turn(agent_id, session_key, message, timeout, env)


def _result(model: FakeModel, call_id: str) -> str:
    for request in reversed(model.requests):
        found = request.tool_result(call_id)
        if found is not None:
            return found
    raise AssertionError(f"the model was never shown a result for {call_id}")


def test_a_task_cannot_reach_another_tasks_folder_or_the_shared_folder(
    tmp_path: Path, fake_model: Callable[..., FakeModel]
) -> None:
    note_path: dict[str, str] = {}
    shared = tmp_path / "shared"
    shared.mkdir()
    (shared / "secret.txt").write_text(_SECRET)

    def look(tool: str, call_id: str, target: Callable[[], str]) -> Callable[[Request], Reply]:
        """A step issuing *tool* on the path *target* gives, once the test knows it."""

        def step(_request: Request) -> Reply:
            where = target()
            return call(tool, call_id=call_id, **{"command" if tool == "bash" else "path": where})

        return step

    a_note = lambda: note_path["a"]  # noqa: E731
    secret = lambda: str(shared / "secret.txt")  # noqa: E731
    model = fake_model(
        sequence=[
            call("write", call_id="w1", path="nota.txt", content=_NOTE),
            say("note written"),
            look("read", "r-other", a_note),
            look("bash", "b-other", lambda: f"cat {a_note()}"),
            look("bash", "b-rel", lambda: f"cat ../{Path(a_note()).parent.name}/nota.txt"),
            look("read", "r-shared", secret),
            look("bash", "b-shared", lambda: f"cat {secret()}"),
            call("bash", call_id="b-ls", command="ls -A"),
            say("looked around"),
        ]
    )
    with (
        _seed_empty_home(tmp_path) as home,
        use_home(dataclasses.replace(current_home(), tool_approval_timeout=0)),
    ):
        register_lab_provider(model)
        build_pod("folk", ("lead", "operator"), work_dir=str(shared), blueprint_name="operate")
        for member in ("folk-lead", "folk-operator"):
            _fleet.meta_set(member, "model", "lab/m")
        record_isolation_on(home)
        assert invoke_pod(["set", "taskFolder", "own", "--pod", "folk"]).exit_code == 0
        run = spec(_PIPELINE)
        probe = _Probe()

        first = _queue.enqueue_task_once("folk", "task of customer A", channel="cli")[0]
        (res_a,) = _sweep.dispatch_pod("folk", runner=probe, spec=run, max_tasks=1)
        a_record = TaskRepository.for_pod("folk").get(first.id)
        assert a_record is not None and a_record.worktree is not None
        a_dir = Path(a_record.worktree.dir)
        assert res_a.status == "waiting_input", res_a.reason
        assert (a_dir / "nota.txt").read_text() == _NOTE
        note_path["a"] = str(a_dir / "nota.txt")

        second = _queue.enqueue_task_once("folk", "task of customer B", channel="cli")[0]
        (res_b,) = _sweep.dispatch_pod("folk", runner=probe, spec=run, max_tasks=1)
        b_record = TaskRepository.for_pod("folk").get(second.id)
        assert b_record is not None and b_record.worktree is not None
        b_dir = Path(b_record.worktree.dir)
        assert res_b.status == "waiting_input", res_b.reason

        assert b_dir != a_dir and b_dir.parent == a_dir.parent
        assert probe.at_start[str(b_dir)] == []
        for call_id, denial in _DENIALS.items():
            shown = _result(model, call_id)
            assert denial in shown, (call_id, shown)
            assert _NOTE not in shown and _SECRET not in shown
        assert "nota.txt" not in _result(model, "b-ls")
        assert (shared / "secret.txt").read_text() == _SECRET
        assert [p.name for p in shared.iterdir()] == ["secret.txt"]

        answer_question("folk", first.id, "accept", {"answer": "done"})
        (res_after,) = _sweep.dispatch_pod("folk", runner=probe, spec=run, max_tasks=1)
        a_after = TaskRepository.for_pod("folk").get(first.id)
        assert a_after is not None and a_after.worktree is not None
        assert res_after.task_id == first.id and res_after.status == "done", res_after.reason
        assert not a_dir.exists()
        assert a_after.worktree.pruned_at
        assert b_dir.is_dir()
