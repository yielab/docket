"""POST /tasks/<project> — enqueue a task over HTTP.

See specs/data/serve-read-api.spec.md ("POST /tasks/<project>") for the
endpoint contract this suite pins. Test classes: TestAuth (Bearer-gated
like ``/dispatch/`` and ``/runs``), TestBadRequests (malformed/invalid
bodies are 400 before ``enqueue_task_once`` runs), TestMissingPod (no pod is
404, not 500), TestPolicyGates (``pre_input`` gate behaves as the CLI
path does, since this route calls the same ``enqueue_task_once``),
TestSuccess (happy path), and TestExecuteUnitDirectly (``execute_unit``
and two extracted phases, called directly with a hand-built
``UnitContext``/``PlannedUnit``).
"""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from tests.support.home import record_isolation_off

from docket.agent.ports import BudgetStop, TurnResult
from docket.kernel.home import Home, use_home
from docket.observability import trace as _trace
from docket.pipeline.domain import gates as _gates
from docket.pipeline.domain import plan as _orch
from docket.tasks.application import record as _record
from docket.tasks.domain.task import HopResult

SUBJECT = "docket.tasks.application.record"


class TestParkedApprovalToken:
    """``_parked_approval_token`` parses the ``approval_parked`` stop's ``key=value`` error
    string -- driven through the real producer so the two are proven against each other."""

    def test_round_trips_the_real_producer(self) -> None:
        from docket.agent.loop import approval_parked_error
        from docket.agent.tools.registry import ToolResult

        result = ToolResult(
            ok=False,
            decision="deny",
            tool="bash",
            call_id="c1",
            denial_kind="approval_parked",
            policy_id="prod-approval",
            reason="policy requires approval",
            approval_token="apr-abc123",
        )
        error = approval_parked_error(result)

        assert _record._parked_approval_token(error) == "apr-abc123"

    def test_none_for_an_ordinary_failure(self) -> None:
        assert _record._parked_approval_token("boom: connection reset") is None

    def test_none_when_the_prefix_matches_but_no_token_field_is_present(self) -> None:
        assert _record._parked_approval_token("approval_parked: tool='bash'") is None


def _unit(step_id: str, gate: _gates.Gate | None = None) -> _orch.PlannedUnit:
    return _orch.PlannedUnit(
        step_id=step_id,
        role=step_id,
        agent=None,
        archetype=None,
        member_id=f"pod-{step_id}",
        gate=gate,
        retries=None,
        timeout=None,
    )


def _hop(step_id: str, *, ok: bool = True, verdict: str | None = None) -> HopResult:
    output = verdict.upper() if verdict else "done"
    return HopResult(role=step_id, step_id=step_id, ok=ok, output=output)


_REVIEW_GATE = _gates.VerdictGate(
    pattern=r"^(APPROVE|REQUEST-CHANGES)\b",
    passValues=["approve"],
    rework=_gates.ReworkEdge(to="implementer", when=["request-changes"], maxCycles=2),
)


class TestReplayPipelinePosition:
    """A failed hop replays to its own index, like a parked one, and consumes no cycle."""

    def _steps(self) -> tuple[_orch.PlannedUnit, ...]:
        return (_unit("lead"), _unit("implementer"), _unit("reviewer", _REVIEW_GATE))

    def test_a_failed_hop_runs_again_instead_of_the_next_step(self) -> None:
        pos = _record.replay_pipeline_position(
            self._steps(), [_hop("lead"), _hop("implementer", ok=False)]
        )
        assert pos.pipeline_index == 1

    def test_a_failed_hop_after_a_rework_keeps_the_rework_state(self) -> None:
        review = _hop("reviewer", verdict="request-changes")
        pos = _record.replay_pipeline_position(
            self._steps(),
            [_hop("lead"), _hop("implementer"), review, _hop("implementer", ok=False)],
        )
        assert pos.pipeline_index == 1
        assert pos.rework_hop is review
        assert pos.rework_counts == {"reviewer": 1}

    def test_the_run_after_a_failed_hop_moves_on_once_it_succeeds(self) -> None:
        pos = _record.replay_pipeline_position(
            self._steps(),
            [_hop("lead"), _hop("implementer", ok=False), _hop("implementer")],
        )
        assert pos.pipeline_index == 2

    def test_an_ok_hop_whose_gate_failed_the_task_runs_again(self) -> None:
        rejected = _hop("reviewer", verdict="request-changes").model_copy(
            update={"gate_failed": True}
        )
        pos = _record.replay_pipeline_position(
            self._steps(), [_hop("lead"), _hop("implementer"), rejected]
        )
        assert pos.pipeline_index == 2
        assert pos.rework_hop is None

    def test_a_failed_verify_is_carried_to_the_step_that_runs_again(self) -> None:
        unverified = _hop("implementer").model_copy(
            update={"gate_failed": True, "verify": {"cmd": "make test", "exitCode": 1}}
        )
        pos = _record.replay_pipeline_position(self._steps(), [_hop("lead"), unverified])
        assert pos.pipeline_index == 1
        assert pos.rework_hop is unverified

    def test_the_run_after_a_failed_gate_moves_on_once_it_passes(self) -> None:
        unverified = _hop("implementer").model_copy(update={"gate_failed": True})
        pos = _record.replay_pipeline_position(
            self._steps(), [_hop("lead"), unverified, _hop("implementer")]
        )
        assert pos.pipeline_index == 2


class TestBudgetOutcomeRaise:
    """A hop's ``budget.raise`` names what raises the limit that stopped it, task tokens included."""

    @staticmethod
    def _outcome(stop: BudgetStop) -> dict[str, Any]:
        run = TurnResult(False, "", {}, budget_stop=stop)
        outcome = _record._budget_outcome(run, tree_changed=False)
        assert outcome is not None
        return outcome.model_dump(by_alias=True)

    def test_a_task_max_tokens_stop_reads_max_tokens(self) -> None:
        got = self._outcome(BudgetStop("tokens", 500, 501, "task"))
        assert (got["source"], got["raise"]) == ("task", "maxTokens")

    def test_a_pod_budget_stop_reads_budget_tokens(self) -> None:
        got = self._outcome(BudgetStop("tokens", 500, 501, "pod_budget"))
        assert (got["source"], got["raise"]) == ("pod_budget", "budgetTokens")

    def test_a_machine_token_stop_reads_the_machine_variable(self) -> None:
        got = self._outcome(BudgetStop("tokens", 100000, 100001, "default"))
        assert (got["source"], got["raise"]) == ("default", "AGENT_LOOP_TOKEN_BUDGET")

    def test_a_step_clock_stop_reads_timeout(self) -> None:
        got = self._outcome(BudgetStop("time", 30, 31, "step"))
        assert got["raise"] == "timeout"


class TestWrittenFiles:
    """``_written_files`` reads the hop's successful ``write``/``edit`` calls from the task's trace."""

    def _call(self, role: str, tool: str, call_id: str, ok: bool = True, **args: Any) -> None:
        def event(kind: str, payload: dict[str, Any]) -> None:
            _trace.trace_event(
                "demo", "agent:demo:t1", role, kind, json.dumps(payload), task_id="t1"
            )

        event("tool_call", {"tool": tool, "callId": call_id, "arguments": json.dumps(args)})
        event("tool_result", {"tool": tool, "callId": call_id, "executed": ok, "ok": ok})

    def test_paths_are_relative_inside_the_folder_absolute_outside_once_each_in_order(
        self, tmp_path: Path
    ) -> None:
        folder = tmp_path / "folder"
        folder.mkdir()
        ctx: Any = SimpleNamespace(project="demo", session_id="agent:demo:t1", task_id="t1")
        with use_home(Home(tmp_path / ".docket")):
            record_isolation_off(tmp_path / ".docket")
            self._call("writer", "write", "c1", path="report.md", content="x")
            self._call("writer", "edit", "c2", path=str(folder / "sub" / "notes.md"))
            self._call("writer", "write", "c3", path="./report.md", content="y")
            self._call("writer", "write", "c4", path="/elsewhere/out.md", content="z")
            self._call("writer", "write", "c5", ok=False, path="denied.md", content="z")
            self._call("writer", "read", "c6", path="read-only.md")
            self._call("reviewer", "write", "c7", path="other-role.md", content="z")

            found = _record._written_files(ctx, "writer", "2000-01-01T00:00:00Z", str(folder))

        assert found == ["report.md", "sub/notes.md", "/elsewhere/out.md"]

    def test_no_trace_window_means_no_files(self, tmp_path: Path) -> None:
        ctx: Any = SimpleNamespace(project="demo", session_id="s", task_id="t1")
        assert _record._written_files(ctx, "writer", "", str(tmp_path)) == []
