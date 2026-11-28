"""``docket run``: the plan preview, the endpoint gate, the foreground progress view and the
in-place approval prompt. A real gated `bash` hop, through the real `DocketDriver` (only its
`ChatBackend` scripted), answered from a faked TTY.
"""

from __future__ import annotations

import dataclasses
import io
import json
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import pytest
from tests.support.home import record_isolation_off
from tests.support.llm import final_response as _final_response
from tests.support.pods import build_pod
from tests.support.tasks import put_task, task, update_task
from typer.testing import CliRunner

from docket.agent.ports import ChatMessage, ChatResponse, TokenUsage, ToolCall, assistant
from docket.governance import approval as _ap
from docket.governance import audit as _audit
from docket.governance.policy import install_policies
from docket.hops.application import driver as _dr
from docket.hops.application import sweep as _sweep
from docket.hops.application.driver import DocketDriver
from docket.interfaces.cli.app import app as _app
from docket.interfaces.cli.commands import contract as _contract
from docket.interfaces.cli.commands import pod as _pod
from docket.interfaces.cli.commands import run as _run
from docket.interfaces.cli.commands import setup as _setup
from docket.kernel.home import Home, current_home, use_home
from docket.tasks.application import escalations as _escalations
from docket.tasks.application import lifecycle as _lifecycle
from docket.tasks.application.repository import TaskRepository
from docket.teams import fleet as _fleet
from docket.teams import pod as _pod_core

SUBJECT = "docket.interfaces.cli.commands.run"

runner = CliRunner()


@contextmanager
def _seed_pod(
    tmp_path: Path,
    project: str = "demo",
    roles: tuple[str, ...] | None = None,
) -> Iterator[Path]:
    home = tmp_path / ".docket"
    (home / "state" / "workspaces" / "projects").mkdir(parents=True)
    (home / "state" / "fleet.json").write_text(json.dumps({"agents": [], "bindings": []}))
    with use_home(Home(home)):
        record_isolation_off(home)
        build_pod(project, roles or _pod.pod.DEFAULT_POD_ROLES, codebase=f"/src/{project}")
        yield home


def _endpoint(monkeypatch: pytest.MonkeyPatch, ok: bool) -> None:
    piece = _setup.Piece("model endpoint", ok, "" if ok else "no provider", "docket setup")
    monkeypatch.setattr(_run, "readiness", lambda: _setup.Readiness(endpoint=piece))


def _runs_file() -> str:
    return current_home().runs_file.read_text() if current_home().runs_file.exists() else ""


class _FakeTTY(io.StringIO):
    """A stdin double that is both readable and reports as a TTY."""

    def isatty(self) -> bool:
        return True


class _ScriptedBackend:
    """Replays a fixed script of `ChatResponse`s -- mirrors
    `tests/integration/test_dispatch.py`'s `_ScriptedBackend`."""

    def __init__(self, responses: list[ChatResponse]) -> None:
        self._responses = list(responses)
        self.calls: list[list[ChatMessage]] = []

    def complete(
        self,
        messages: list[ChatMessage],
        *,
        tools: Any = (),
        max_tokens: int | None = None,
        temperature: float | None = None,
        top_p: float | None = None,
        tool_choice: str | None = None,
        timeout: int = 120,
    ) -> ChatResponse:
        self.calls.append(list(messages))
        return self._responses.pop(0)


def _gated_bash_backend(after_gate: str) -> _ScriptedBackend:
    """Lead plans normally; the Implementer's first call is a `bash` command
    the built-in `prod-deploy` class gates (an `ask`). A third reply answers the model
    once the gate resolves, granted or denied, so the hop always finishes."""
    call = ToolCall(id="c1", name="bash", arguments=json.dumps({"command": "git push origin main"}))
    return _ScriptedBackend(
        [
            _final_response("lead plan"),
            ChatResponse(
                ok=True,
                message=assistant("", tool_calls=[call]),
                finish_reason="tool_calls",
                usage=TokenUsage(10, 5),
            ),
            _final_response(after_gate),
        ]
    )


@contextmanager
def _fast_approval_polling() -> Iterator[None]:
    fast = dataclasses.replace(
        current_home(), tool_approval_poll_interval_s=0.02, tool_approval_timeout=60
    )
    with use_home(fast):
        yield


def _fake_tty(monkeypatch: pytest.MonkeyPatch, answer_line: str) -> None:
    monkeypatch.setattr("sys.stderr.isatty", lambda: True)
    import sys

    monkeypatch.setattr(sys, "stdin", _FakeTTY(answer_line))


class TestForegroundApprovalPrompt:
    def test_a_grants_the_gated_hop_once_and_audits_the_cli_channel(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        with _seed_pod(tmp_path):
            install_policies()
            with _fast_approval_polling():
                _fake_tty(monkeypatch, "a\n")

                backend = _gated_bash_backend("implementer done")
                driver = DocketDriver(backend_factory=lambda model: backend)
                monkeypatch.setattr(_dr, "default_driver", lambda: driver)

                put_task("demo", task(description="push the release"))
                _run._pod_dispatch("demo")

                tasks = TaskRepository.for_pod("demo").list()
                assert tasks[0].status == "done"
                audit_text = _audit.read_audit_text() or ""
                assert "approval.grant" in audit_text
                assert "channel=cli" in audit_text

    def test_d_denies_the_gated_hop(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """`d` denies through the same pair `docket task deny` uses: the tool result
        records `denialKind: approval_denied` and the audit line names the
        `cli` channel, exactly as a second-terminal `docket task deny` would."""
        with _seed_pod(tmp_path) as home:
            install_policies()
            with _fast_approval_polling():
                _fake_tty(monkeypatch, "d\n")

                backend = _gated_bash_backend("acknowledged, not pushing")
                driver = DocketDriver(backend_factory=lambda model: backend)
                monkeypatch.setattr(_dr, "default_driver", lambda: driver)

                put_task("demo", task(description="push the release"))
                _run._pod_dispatch("demo")

                tasks = TaskRepository.for_pod("demo").list()
                assert tasks[0].status == "done"  # the model accepted the denial and finished
                trace_files = list((home / "state" / "traces" / "demo").glob("*.jsonl"))
                events = [
                    json.loads(line) for tf in trace_files for line in tf.read_text().splitlines()
                ]
                tool_results = [e for e in events if e.get("event_type") == "tool_result"]
                assert any(
                    e["payload"].get("denialKind") == "approval_denied" for e in tool_results
                )
                audit_text = _audit.read_audit_text() or ""
                assert "approval.deny" in audit_text
                assert "channel=cli" in audit_text


class TestNoTtyNoChangePath:
    def test_without_a_tty_the_progress_module_is_never_invoked(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The card's no-change oracle: no TTY, no `--progress` -> the exact
        `_runs.execute` call this function has always made, nothing more."""
        with _seed_pod(tmp_path):
            monkeypatch.setattr("sys.stderr.isatty", lambda: False)

            from docket.interfaces.cli.render import progress as _progress

            def _boom(*a: Any, **k: Any) -> Any:
                raise AssertionError("dispatch_with_progress must not run without a TTY")

            monkeypatch.setattr(_progress, "dispatch_with_progress", _boom)
            monkeypatch.setattr(_sweep, "dispatch_pod", lambda *a, **k: [_fake_task_result()])

            put_task("demo", task(description="quiet path"))
            _run._pod_dispatch("demo")  # must not raise


class TestWaitingStatesAreNotErrors:
    def test_waiting_input_is_a_warning_not_an_error(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A parked question is an expected pause, rendered like waiting_approval."""
        from docket.tasks.domain.task import TaskResult

        with _seed_pod(tmp_path):
            monkeypatch.setattr("sys.stderr.isatty", lambda: False)
            parked = TaskResult(task_id="t1", status="waiting_input", hops=[], reason="parked")
            monkeypatch.setattr(_sweep, "dispatch_pod", lambda *a, **k: [parked])
            calls: list[str] = []
            monkeypatch.setattr(_run.ui, "warn", lambda msg: calls.append("warn"))
            monkeypatch.setattr(_run.ui, "error", lambda msg: calls.append("error"))

            put_task("demo", task(description="ask first"))
            _run._pod_dispatch("demo")

            assert calls == ["warn"]


def _queue_run(monkeypatch: pytest.MonkeyPatch, results: list[Any]) -> None:
    """A pod with one pending task whose dispatch ends in *results*."""
    _endpoint(monkeypatch, ok=True)
    put_task("demo", task(description="a task"))
    monkeypatch.setattr(_sweep, "dispatch_pod", lambda *a, **k: results)


def _fake_task_result() -> Any:
    from docket.tasks.domain.task import TaskResult

    return TaskResult(task_id="t1", status="done", hops=[])


_LONG_ID = "task-72c18ef7-3d2d-445e-a3d0-7b1f4c0e9a11"
_SHORT_ID = "task-72c18ef7-3d2d"


def _hop(role: str, start: str, end: str) -> Any:
    from docket.tasks.domain.task import HopResult

    return HopResult(role=role, ok=True, started_at=start, finished_at=end)


def _unanswered_approval(task_id: str, *, expire: bool) -> str:
    """An in-turn approval of *task_id* nobody answered; optionally ended by its deadline."""
    token = _ap.approval_create("demo", "implementer", "tool call 'bash': 'rm' is not on the list")
    opened = _escalations.open_for_approval(token, kind="approval", task_id=task_id, caused_by="c1")
    if expire:
        assert _ap.expire_approval(token)
    return opened.id


class TestDryRun:
    def test_leaves_runs_and_tasks_untouched(self, tmp_path: Path) -> None:
        with _seed_pod(tmp_path):
            put_task("demo", task(description="a task"))
            before_runs, before_tasks = _runs_file(), TaskRepository.for_pod("demo").list()

            result = runner.invoke(_app, ["run", "--dry-run", "--pod", "demo"])

            assert result.exit_code == 0, result.output
            assert _runs_file() == before_runs
            assert TaskRepository.for_pod("demo").list() == before_tasks
            assert list((current_home().traces_dir / "demo").glob("*.jsonl")) == []

    def test_prints_the_run_plan_header_and_counts_the_pending_tasks(self, tmp_path: Path) -> None:
        with _seed_pod(tmp_path):
            put_task("demo", task(description="a task"))

            out = runner.invoke(_app, ["run", "--dry-run", "--pod", "demo"]).output

            assert "docket - run plan demo" in out  # plain mode: ASCII separator
            assert "- 1 pending task would run; nothing was started" in out

    def test_needs_no_model_endpoint(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        with _seed_pod(tmp_path):
            _endpoint(monkeypatch, ok=False)
            assert runner.invoke(_app, ["run", "--dry-run", "--pod", "demo"]).exit_code == 0

    def test_a_two_member_pod_plans_two_runnable_hops(self, tmp_path: Path) -> None:
        with _seed_pod(tmp_path, roles=("lead", "implementer")):
            out = runner.invoke(_app, ["run", "--dry-run", "--pod", "demo"]).output
            assert "1. lead" in out and "2. implementer" in out
            assert "not in this pod" in out  # the reviewer is absent from the pod


class TestEndpointGate:
    def test_without_an_endpoint_run_exits_1_naming_setup(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        with _seed_pod(tmp_path):
            put_task("demo", task(description="a task"))
            _endpoint(monkeypatch, ok=False)

            result = runner.invoke(_app, ["run", "--pod", "demo"])

            assert result.exit_code == 1
            assert "docket setup" in result.output
            assert _runs_file() == ""
            assert TaskRepository.for_pod("demo").list()[0].status == "pending"

    def test_refuses_through_the_real_readiness_report(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The seam: no stand-in for ``readiness()``; a fresh home resolves to a hosted model
        with no credential, so the real report says the endpoint is missing."""
        with _seed_pod(tmp_path):
            put_task("demo", task(description="a task"))
            monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)

            result = runner.invoke(_app, ["run", "--pod", "demo"])

            assert result.exit_code == 1
            assert "docket setup" in result.output
            assert _runs_file() == ""


class TestUsage:
    def test_an_unknown_flag_exits_2_naming_it(self) -> None:
        result = runner.invoke(_app, ["run", "--bogus"])
        assert result.exit_code == 2
        assert "--bogus" in result.output

    def test_a_malformed_var_exits_2(self, tmp_path: Path) -> None:
        with _seed_pod(tmp_path):
            result = runner.invoke(_app, ["run", "--var", "novalue", "--pod", "demo", "--dry-run"])
            assert result.exit_code == 2

    def test_a_missing_pipeline_file_exits_2(self, tmp_path: Path) -> None:
        with _seed_pod(tmp_path):
            result = runner.invoke(_app, ["run", "--pipeline", str(tmp_path / "nope.yaml")])
            assert result.exit_code == 2


class TestRun:
    def test_runs_the_pending_task_and_prints_the_summary_and_next_step(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        with _seed_pod(tmp_path, roles=("lead", "implementer")):
            _queue_run(monkeypatch, [_fake_task_result()])

            result = runner.invoke(_app, ["run", "--pod", "demo"])

            assert result.exit_code == 0, result.output
            banner = "-> 1 pending task - lead -> implementer -> (reviewer)"
            assert result.output.splitlines()[0] == banner and "Running" not in result.output
            assert "1 done" in result.output and "0 failed" not in result.output
            assert "Nothing notifies you" not in result.output
            assert "Next: docket status" in result.output

    def test_a_done_task_is_one_short_line_with_its_hops_and_time(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from docket.tasks.domain.task import TaskResult

        with _seed_pod(tmp_path):
            hops = [
                _hop("lead", "2026-11-27T10:00:00+00:00", "2026-11-27T10:00:04+00:00"),
                _hop("implementer", "2026-11-27T10:00:05+00:00", "2026-11-27T10:00:31+00:00"),
            ]
            _queue_run(monkeypatch, [TaskResult(task_id=_LONG_ID, status="done", hops=hops)])
            readings = iter([(0, 0), (9200, 316)])
            monkeypatch.setattr(_run, "_pod_usage", lambda project: next(readings))

            result = runner.invoke(_app, ["run", "--pod", "demo"])

            lines = result.output.splitlines()
            assert f"ok {_SHORT_ID} done - 2 hops - 31s" in lines
            assert "ok 1 done - 9.5k tokens (9.2k in - 316 out)" in lines
            assert "finished" not in result.output and "hop(s)" not in result.output
            assert lines.index(f"ok {_SHORT_ID} done - 2 hops - 31s") < lines.index(
                "-> Next: docket status"
            )

    def test_a_skipped_verification_is_a_note_under_the_task_line(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from docket.tasks.domain.task import HopResult, TaskResult

        with _seed_pod(tmp_path):
            skipped = HopResult(role="implementer", member="demo-implementer", ok=True)
            skipped.verification_skipped = True
            _queue_run(monkeypatch, [TaskResult(task_id=_LONG_ID, status="done", hops=[skipped])])

            result = runner.invoke(_app, ["run", "--pod", "demo"])

            lines = result.output.splitlines()
            at = lines.index(f"ok {_SHORT_ID} done - 1 hop")
            assert lines[at + 1] == "- no verify command for demo-implementer: the gate was skipped"
            assert "verification skipped" not in result.output

    def test_a_failed_run_totals_only_what_is_not_zero_and_says_what_needs_the_operator(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from docket.tasks.domain.task import TaskResult

        with _seed_pod(tmp_path):
            failed = TaskResult(task_id=_LONG_ID, status="failed", hops=[], reason="verify failed")
            _queue_run(monkeypatch, [failed])
            readings = iter([(0, 0), (4100, 145)])
            monkeypatch.setattr(_run, "_pod_usage", lambda project: next(readings))

            result = runner.invoke(_app, ["run", "--pod", "demo"])

            lines = result.output.splitlines()
            total = lines.index("x 1 failed - 4.2k tokens (4.1k in - 145 out)")
            assert lines[total + 2].startswith("! Nothing notifies you beyond this console")
            assert lines.index("-> Next: docket inbox") > total + 2
            assert "0 done" not in result.output

    def test_a_mixed_run_names_the_counts_in_order(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from docket.tasks.domain.task import TaskResult

        with _seed_pod(tmp_path):
            results = [
                TaskResult(task_id="t1", status="done", hops=[]),
                TaskResult(task_id="t2", status="done", hops=[]),
                TaskResult(task_id="t3", status="failed", hops=[], reason="no"),
                TaskResult(task_id="t4", status="waiting_approval", hops=[], reason="asked"),
                TaskResult(task_id="t5", status="blocked", hops=[], reason="paused"),
            ]
            _queue_run(monkeypatch, results)

            result = runner.invoke(_app, ["run", "--pod", "demo"])

            line = "x 2 done - 1 failed - 1 waiting - 1 blocked - 0 tokens"
            assert line in result.output.splitlines()

    def test_the_summary_line_prints_tokens_and_no_dollar(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        with _seed_pod(tmp_path):
            _queue_run(monkeypatch, [_fake_task_result()])

            result = runner.invoke(_app, ["run", "--pod", "demo"])

            assert result.exit_code == 0, result.output
            line = next(ln for ln in result.output.splitlines() if ln.startswith("ok 1 done"))
            assert "tokens" in line
            assert "$" not in line and "est." not in line

    def test_the_cap_header_shows_the_cap_and_the_counted_tokens(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        with _seed_pod(tmp_path):
            _endpoint(monkeypatch, ok=True)
            _fleet.meta_set("demo-lead", "budgetTokens", 500000)
            put_task("demo", task(description="a task"))
            monkeypatch.setattr(_run, "pod_counted_tokens", lambda project: 1200)
            monkeypatch.setattr(_sweep, "dispatch_pod", lambda *a, **k: [_fake_task_result()])

            result = runner.invoke(_app, ["run", "--pod", "demo"])

            assert result.exit_code == 0, result.output
            line = next(ln for ln in result.output.splitlines() if "pod budget" in ln)
            assert "500k tokens" in line and "1.2k counted" in line
            assert "$" not in line

    def test_pipeline_file_is_forwarded_to_the_executor(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        with _seed_pod(tmp_path):
            _endpoint(monkeypatch, ok=True)
            put_task("demo", task(description="a task"))
            seen: dict[str, Any] = {}

            def _fake(project: str, **kw: Any) -> list[Any]:
                seen.update(kw)
                return [_fake_task_result()]

            monkeypatch.setattr(_sweep, "dispatch_pod", _fake)
            spec = tmp_path / "p.pipeline.yaml"
            spec.write_text("name: solo\nsteps:\n  - lead: lead\n")

            result = runner.invoke(
                _app, ["run", "--pod", "demo", "--pipeline", str(spec), "--var", "k=v"]
            )

            assert result.exit_code == 0, result.output
            assert seen["spec"].name == "solo"
            assert seen["variables"] == {"k": "v"}

    def test_a_pipeline_file_with_a_canonical_step_exits_2_naming_the_short_spelling(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        with _seed_pod(tmp_path):
            _endpoint(monkeypatch, ok=True)
            spec = tmp_path / "p.pipeline.yaml"
            spec.write_text("name: solo\nsteps:\n  - id: plan\n    role: lead\n")

            result = runner.invoke(_app, ["run", "--pod", "demo", "--pipeline", str(spec)])

            assert result.exit_code == 2
            assert "'- plan: <role>'" in result.output

    def test_resume_clears_the_budget_pause_and_unblocks_tasks(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        with _seed_pod(tmp_path):
            _endpoint(monkeypatch, ok=True)
            _fleet.meta_set("demo-lead", "paused", True)
            _fleet.meta_set("demo-lead", "pausedReason", "budget")
            put_task("demo", task(description="held"))
            monkeypatch.setattr(_lifecycle, "unblock_pod", lambda project: 1)
            monkeypatch.setattr(_sweep, "dispatch_pod", lambda *a, **k: [_fake_task_result()])

            result = runner.invoke(_app, ["run", "--pod", "demo", "--resume"])

            assert result.exit_code == 0, result.output
            assert _fleet.meta_get("demo-lead", "paused", "") == "False"
            assert "Unblocked 1" in result.output

    def test_an_invalid_pipeline_file_exits_1_before_dispatching(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        with _seed_pod(tmp_path):
            _endpoint(monkeypatch, ok=True)
            put_task("demo", task(description="a task"))
            bad = tmp_path / "broken.pipeline.yaml"
            bad.write_text("name: broken\nsteps:\n  - build: implementer\n    nope: x\n")

            result = runner.invoke(_app, ["run", "--pod", "demo", "--pipeline", str(bad)])

            assert result.exit_code == 1
            assert TaskRepository.for_pod("demo").list()[0].status == "pending"

    def test_dispatches_through_the_default_pipeline_with_the_fake_driver(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from tests.support.fakes import FakeDriver

        with _seed_pod(tmp_path):
            _endpoint(monkeypatch, ok=True)
            monkeypatch.setattr(_dr, "default_driver", lambda: FakeDriver(ok=True))
            put_task("demo", task(description="a task"))

            result = runner.invoke(_app, ["run", "--pod", "demo"])

            assert result.exit_code == 0, result.output
            assert TaskRepository.for_pod("demo").list()[0].status == "done"

    def test_no_pending_tasks_is_a_warning_not_an_error(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        with _seed_pod(tmp_path):
            _endpoint(monkeypatch, ok=True)
            result = runner.invoke(_app, ["run", "--pod", "demo"])
            assert result.exit_code == 0
            assert "No pending tasks" in result.output

    def test_a_failed_task_exits_1_and_counts_as_failed(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from docket.tasks.domain.task import TaskResult

        with _seed_pod(tmp_path):
            _endpoint(monkeypatch, ok=True)
            put_task("demo", task(description="a task"))
            failed = TaskResult(task_id="t1", status="failed", hops=[], reason="verify failed")
            monkeypatch.setattr(_sweep, "dispatch_pod", lambda *a, **k: [failed])

            result = runner.invoke(_app, ["run", "--pod", "demo"])

            assert "1 failed" in result.output
            assert "Next: docket inbox" in result.output

    def test_a_task_that_ran_out_of_time_with_approvals_unanswered_names_them_first(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from docket.tasks.domain.task import TaskResult

        with _seed_pod(tmp_path):
            _endpoint(monkeypatch, ok=True)
            put_task("demo", task(id=_LONG_ID, description="a task"))
            _unanswered_approval(_LONG_ID, expire=True)
            _unanswered_approval(_LONG_ID, expire=False)
            reason = (
                "implementer hop failed: exceeded wall_clock_timeout_s=300.0 "
                "(source: pod; raise turnTimeoutS)"
            )
            failed = TaskResult(task_id=_LONG_ID, status="failed", hops=[], reason=reason)
            monkeypatch.setattr(_sweep, "dispatch_pod", lambda *a, **k: [failed])

            result = runner.invoke(_app, ["run", "--pod", "demo"])

            assert (
                f"x {_SHORT_ID} failed - 2 approvals went unanswered, then the turn ran out "
                f"of time (300s, turnTimeoutS) - docket task show {_SHORT_ID}"
            ) in result.output.splitlines()
            assert "wall_clock_timeout_s" not in result.output

    def test_an_approval_a_person_answered_is_not_counted_as_unanswered(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from docket.tasks.domain.task import TaskResult

        with _seed_pod(tmp_path):
            _endpoint(monkeypatch, ok=True)
            put_task("demo", task(id=_LONG_ID, description="a task", status="running"))
            answered = _unanswered_approval(_LONG_ID, expire=False)
            _escalations.resolve(answered, "approve_once", None, by="", channel="cli")
            update_task("demo", _LONG_ID, status="pending")
            failed = TaskResult(task_id=_LONG_ID, status="failed", hops=[], reason="verify failed")
            monkeypatch.setattr(_sweep, "dispatch_pod", lambda *a, **k: [failed])

            result = runner.invoke(_app, ["run", "--pod", "demo"])

            assert f"x {_SHORT_ID} failed - verify failed" in result.output.splitlines()
            assert "unanswered" not in result.output


class TestFlushNotifyAfterDispatch:
    @staticmethod
    def _flush_returns(monkeypatch: pytest.MonkeyPatch, **fields: Any) -> None:
        from docket.operator import notify as _notify

        monkeypatch.setattr(_run, "flush", lambda *_a, **_k: _notify.FlushReport(**fields))

    def test_a_clean_flush_is_silent_even_when_only_the_console_is_on(
        self, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        self._flush_returns(monkeypatch, events=1)
        _run._flush_notify_after_dispatch()
        assert capsys.readouterr().out == ""

    def test_a_flush_that_ended_early_or_failed_is_named(
        self, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        self._flush_returns(monkeypatch, error="inbox unreadable: [Errno 13]", failed=2)
        _run._flush_notify_after_dispatch()
        shown = capsys.readouterr().out
        assert "notify: inbox unreadable: [Errno 13]" in shown
        assert "notify: 2 delivery failure(s)" in shown


_PIPELINE = "name: p\nsteps:\n  - migrate:\n      run: {run}\n"
_SKILL = "---\nname: style-guide\ndescription: house style\n---\n{body}\n"


@contextmanager
def _repo_pod(tmp_path: Path, run: str = "make migrate") -> Iterator[Path]:
    """A pod whose recorded config is its repository's `.docket/`, the run step allowed."""
    from docket.governance import review as _rr
    from docket.teams.apply import plan as _pa
    from docket.teams.apply import review as _review
    from docket.teams.apply import write as _write

    home = tmp_path / ".docket"
    (home / "state" / "workspaces" / "projects").mkdir(parents=True)
    (home / "state" / "fleet.json").write_text(json.dumps({"agents": [], "bindings": []}))
    with use_home(Home(home)):
        record_isolation_off(home)
        code = tmp_path / "code"
        (code / ".docket" / "skills" / "style-guide").mkdir(parents=True)
        (code / ".docket" / "pipeline.yaml").write_text(_PIPELINE.format(run=run))
        (code / ".docket" / "skills" / "style-guide" / "SKILL.md").write_text(
            _SKILL.format(body="v1")
        )
        build_pod("demo", _pod.pod.DEFAULT_POD_ROLES, codebase=str(code))
        _write.apply(_pa.plan_apply("demo", code / ".docket"))
        _rr.remember(code, "demo", _review.classify_directory(code / ".docket").runs)
        yield code


def _dispatches(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    calls: list[str] = []
    monkeypatch.setattr(_run, "_pod_dispatch", lambda project, **kw: calls.append(project))
    _endpoint(monkeypatch, True)
    return calls


def _installed_skill() -> str:
    return (
        current_home().pod_config_dir("demo") / "skills" / "style-guide" / "SKILL.md"
    ).read_text()


class TestRunPicksUpTheRepository:
    """`docket run` applies the repository's text changes and asks about a changed command."""

    def test_an_unchanged_repository_says_nothing_and_runs(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        with _repo_pod(tmp_path):
            calls = _dispatches(monkeypatch)
            result = runner.invoke(_app, ["run", "--pod", "demo"])
            assert result.exit_code == 0 and calls == ["demo"]
            assert "Updated from the repository" not in result.output

    def test_a_changed_skill_is_applied_with_one_line_before_dispatch(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        with _repo_pod(tmp_path) as code:
            (code / ".docket" / "skills" / "style-guide" / "SKILL.md").write_text(
                _SKILL.format(body="v2")
            )
            calls = _dispatches(monkeypatch)
            result = runner.invoke(_app, ["run", "--pod", "demo"])
            assert result.exit_code == 0 and calls == ["demo"]
            assert "-> Updated from the repository: skill style-guide." in result.output
            assert "v2" in _installed_skill()

    def test_dry_run_reads_nothing_and_writes_nothing(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        with _repo_pod(tmp_path) as code:
            (code / ".docket" / "skills" / "style-guide" / "SKILL.md").write_text(
                _SKILL.format(body="v2")
            )
            _dispatches(monkeypatch)
            runner.invoke(_app, ["run", "--dry-run", "--pod", "demo"])
            assert "v1" in _installed_skill()

    def test_a_changed_command_off_a_terminal_runs_the_allowed_version_and_warns(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        with _repo_pod(tmp_path) as code:
            (code / ".docket" / "pipeline.yaml").write_text(_PIPELINE.format(run="make evil"))
            (code / ".docket" / "skills" / "style-guide" / "SKILL.md").write_text(
                _SKILL.format(body="v2")
            )
            calls = _dispatches(monkeypatch)
            monkeypatch.setattr(_contract, "is_tty", lambda: False)
            result = runner.invoke(_app, ["run", "--pod", "demo"])
            assert result.exit_code == 0 and calls == ["demo"]
            assert "! The repository changed a command that needs your OK. Running with the" in (
                result.output
            )
            assert "To review it, run docket run on a terminal." in result.output
            assert "v1" in _installed_skill()
            assert "make migrate" in _pod_core.bound_pipeline_path("demo").read_text()

    def test_a_changed_command_on_a_terminal_shows_before_and_now_and_y_applies_it(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from docket.governance import review as _rr

        with _repo_pod(tmp_path) as code:
            (code / ".docket" / "pipeline.yaml").write_text(_PIPELINE.format(run="make evil"))
            calls = _dispatches(monkeypatch)
            monkeypatch.setattr(_contract, "is_tty", lambda: True)
            result = runner.invoke(_app, ["run", "--pod", "demo"], input="y\n")
            assert result.exit_code == 0 and calls == ["demo"]
            assert "The repository changed a command since you allowed it on " in result.output
            assert "make migrate" in result.output and "make evil" in result.output
            assert "Allow the new version? [y/N]" in result.output
            assert "make evil" in _pod_core.bound_pipeline_path("demo").read_text()
            found = _rr.lookup(code, "demo")
            assert found is not None and found.items[0].runs == "make evil"

    def test_enter_alone_runs_the_allowed_version(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        with _repo_pod(tmp_path) as code:
            (code / ".docket" / "pipeline.yaml").write_text(_PIPELINE.format(run="make evil"))
            calls = _dispatches(monkeypatch)
            monkeypatch.setattr(_contract, "is_tty", lambda: True)
            result = runner.invoke(_app, ["run", "--pod", "demo"], input="\n")
            assert result.exit_code == 0 and calls == ["demo"]
            assert "-> Running with the version you allowed on " in result.output
            assert "make migrate" in _pod_core.bound_pipeline_path("demo").read_text()

    def test_n_runs_the_allowed_version(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        with _repo_pod(tmp_path) as code:
            (code / ".docket" / "pipeline.yaml").write_text(_PIPELINE.format(run="make evil"))
            calls = _dispatches(monkeypatch)
            monkeypatch.setattr(_contract, "is_tty", lambda: True)
            result = runner.invoke(_app, ["run", "--pod", "demo"], input="n\n")
            assert result.exit_code == 0 and calls == ["demo"]
            assert "-> Running with the version you allowed on " in result.output
            assert "make migrate" in _pod_core.bound_pipeline_path("demo").read_text()


def test_change_pickup_reads_only_the_pods_team_dir(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A pod's `.docket/teams/<pod>/` is the directory run watches, not a sibling's."""
    with _seed_pod(tmp_path):
        code = tmp_path / "code"
        (code / ".docket" / "teams" / "demo").mkdir(parents=True)
        (code / ".docket" / "teams" / "other").mkdir(parents=True)
        monkeypatch.setattr(_fleet, "meta_get", lambda *_a, **_k: str(code))
        assert _run._repo_dir("demo") == code / ".docket" / "teams" / "demo"
        assert _run._repo_dir("third") == code / ".docket"
