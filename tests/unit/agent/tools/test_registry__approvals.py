"""The approval postures at the dispatch chokepoint: park, the in-turn wait, pre-grants."""

from __future__ import annotations

import dataclasses
import datetime as _dt
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from tests.support import home as _support_home
from tests.support import llm as _support_llm
from tests.support import pods as _support_pods
from tests.support.approvals import SteppingClock
from tests.support.cli import call as _call

from docket.agent.tools.registry import (
    Pregrant,
    ToolContext,
    dispatch_tool,
)
from docket.governance import approval as core_approval
from docket.governance import approval_pregrant
from docket.hops.application.builtin_tools import builtin_registry
from docket.kernel.clock import use_clock
from docket.kernel.home import current_home, use_home
from docket.kernel.operator_contract import canonical_args_digest

SUBJECT = "docket.agent.tools.registry"


_isolate_gates = _support_home.isolate_gates


workspace = _support_pods.workspace_with_files


ctx = _support_llm.ctx_in_workspace


class TestParkMode:
    """``approval_mode="park"`` (ADR 0016 §2): the chokepoint records the exact call
    and ends the turn without waiting -- unlike "wait", nothing here blocks the
    calling thread on ``wait_for_approval``."""

    def test_park_records_the_call_and_returns_without_waiting(self, ctx: ToolContext) -> None:
        ctx.approval_mode = "park"
        start = time.monotonic()
        res = dispatch_tool(_call("bash", '{"command": "rm x"}'), ctx, builtin_registry())
        elapsed = time.monotonic() - start

        assert elapsed < 1.0
        assert not res.executed
        assert res.decision == "deny"
        assert res.denial_kind == "approval_parked"
        assert res.approval_token

        pending = core_approval.list_pending()
        assert len(pending) == 1
        record = pending[0]
        assert record["token"] == res.approval_token
        assert record["context"]["tool"] == "bash"
        assert record["context"]["parked"] is True
        assert record["context"]["argsDigest"] == canonical_args_digest("bash", {"command": "rm x"})

    def test_park_names_the_task_it_serves(self, ctx: ToolContext) -> None:
        """The inbox folds a parked approval into its task only through `context.taskId`;
        without it the same approval is listed, and notified, twice."""
        ctx.approval_mode = "park"
        ctx.task_id = "task-42"
        dispatch_tool(_call("bash", '{"command": "rm x"}'), ctx, builtin_registry())
        (record,) = core_approval.list_pending()
        assert record["context"]["taskId"] == "task-42"

    def test_park_without_a_task_records_no_task_id(self, ctx: ToolContext) -> None:
        ctx.approval_mode = "park"
        dispatch_tool(_call("bash", '{"command": "rm x"}'), ctx, builtin_registry())
        (record,) = core_approval.list_pending()
        assert "taskId" not in record["context"]

    def test_park_records_the_calling_project_and_role(self, workspace: Path) -> None:
        ctx = ToolContext(
            agent_id="demo-implementer",
            roots=(workspace,),
            timeout=10,
            project="alpha",
            role="implementer",
            approval_mode="park",
        )
        res = dispatch_tool(_call("bash", '{"command": "rm x"}'), ctx, builtin_registry())
        record = core_approval.approval_get(res.approval_token)
        assert record["context"]["project"] == "alpha"
        assert record["context"]["role"] == "implementer"

    def test_park_carries_the_given_expiry_onto_the_record(self, ctx: ToolContext) -> None:
        ctx.approval_mode = "park"
        ctx.approval_expires_at = "2099-01-01T00:00:00Z"
        res = dispatch_tool(_call("bash", '{"command": "rm x"}'), ctx, builtin_registry())
        record = core_approval.approval_get(res.approval_token)
        assert record["expiresAt"] == "2099-01-01T00:00:00Z"


class TestWaitMode:
    """An in-turn approval records the moment its waiter denies it, never later than the turn."""

    @pytest.fixture()
    def clock(self, monkeypatch: pytest.MonkeyPatch) -> Iterator[SteppingClock]:
        stepping = SteppingClock()
        monkeypatch.setattr(core_approval, "pause", stepping.advance)
        with (
            use_home(
                dataclasses.replace(
                    current_home(), tool_approval_timeout=120, tool_approval_poll_interval_s=2
                )
            ),
            use_clock(stepping),
        ):
            yield stepping

    def _ask(self, ctx: ToolContext) -> dict[str, Any]:
        res = dispatch_tool(_call("bash", '{"command": "rm x"}'), ctx, builtin_registry())
        assert res.denied and not res.executed
        (record,) = core_approval.list_records()
        return record

    @staticmethod
    def _epoch(stamp: str) -> float:
        return (
            _dt.datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=_dt.UTC).timestamp()
        )

    def test_the_record_expires_when_the_waiter_denies_it(
        self, ctx: ToolContext, clock: SteppingClock
    ) -> None:
        asked = clock.monotonic()
        record = self._ask(ctx)

        assert record["state"] == "denied"
        assert abs(self._epoch(record["expiresAt"]) - clock.monotonic()) <= 1
        assert clock.monotonic() - asked == 120

    def test_a_turn_with_thirty_seconds_left_ends_the_wait_with_the_turn(
        self, ctx: ToolContext, clock: SteppingClock
    ) -> None:
        asked = clock.monotonic()
        ctx.deadline = asked + 30
        record = self._ask(ctx)

        assert clock.monotonic() - asked == 30
        assert abs(self._epoch(record["expiresAt"]) - (asked + 30)) <= 1

    def test_a_turn_with_no_time_left_denies_at_once(
        self, ctx: ToolContext, clock: SteppingClock
    ) -> None:
        asked = clock.monotonic()
        ctx.deadline = asked - 5
        record = self._ask(ctx)

        assert clock.monotonic() == asked
        assert abs(self._epoch(record["expiresAt"]) - asked) <= 1

    def test_a_turn_with_time_to_spare_keeps_the_hops_own_bound(
        self, ctx: ToolContext, clock: SteppingClock
    ) -> None:
        asked = clock.monotonic()
        ctx.deadline = asked + 3600
        ctx.approval_timeout = 40
        record = self._ask(ctx)

        assert clock.monotonic() - asked == 40
        assert abs(self._epoch(record["expiresAt"]) - (asked + 40)) <= 1

    def test_park_keeps_the_stores_expiry_whatever_the_turn_has_left(
        self, ctx: ToolContext, clock: SteppingClock
    ) -> None:
        asked = clock.monotonic()
        ctx.approval_mode = "park"
        ctx.deadline = asked + 30
        record = self._ask(ctx)

        assert record["state"] == "pending"
        assert self._epoch(record["expiresAt"]) - asked == current_home().approval_timeout


class TestPreGrants:
    """A single-use pre-grant (a human already approved this exact call, ahead of
    time) is checked first in the ask branch, regardless of ``approval_mode``."""

    def test_a_matching_pregrant_runs_the_handler_without_asking(self, ctx: ToolContext) -> None:
        digest = canonical_args_digest("bash", {"command": "rm x"})
        token = approval_pregrant.create_pregrant("operator", "tool", "bash", digest, channel="cli")
        ctx.approval_mode = "refuse"  # a pre-grant must win even over "refuse"
        ctx.pregrants = (Pregrant(token=token, tool="bash", args_digest=digest),)

        mismatch = dispatch_tool(_call("bash", '{"command": "rm y"}'), ctx, builtin_registry())
        assert mismatch.decision == "deny"  # this call's own digest never matched the grant

        matching = dispatch_tool(_call("bash", '{"command": "rm x"}'), ctx, builtin_registry())
        assert matching.decision == "allow"
        assert matching.executed
        assert matching.approval_token == token

    def test_an_identical_second_call_asks_again(self, ctx: ToolContext) -> None:
        digest = canonical_args_digest("bash", {"command": "rm x"})
        token = approval_pregrant.create_pregrant("operator", "tool", "bash", digest, channel="cli")
        ctx.pregrants = (Pregrant(token=token, tool="bash", args_digest=digest),)

        first = dispatch_tool(_call("bash", '{"command": "rm x"}', "c1"), ctx, builtin_registry())
        second = dispatch_tool(_call("bash", '{"command": "rm x"}', "c2"), ctx, builtin_registry())

        assert first.decision == "allow"
        assert second.decision == "deny"  # the pre-grant was already spent
        assert second.approval_token != token

    def test_a_different_argument_does_not_match(self, ctx: ToolContext) -> None:
        digest = canonical_args_digest("bash", {"command": "rm x"})
        token = approval_pregrant.create_pregrant("operator", "tool", "bash", digest, channel="cli")
        ctx.pregrants = (Pregrant(token=token, tool="bash", args_digest=digest),)

        res = dispatch_tool(_call("bash", '{"command": "rm y"}'), ctx, builtin_registry())
        assert res.decision == "deny"
        assert (
            approval_pregrant.consume_pregrant(token) is True
        )  # never spent by the mismatch above
