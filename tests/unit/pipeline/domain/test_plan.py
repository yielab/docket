"""`pipeline/domain/plan.py` — the pipeline executor's planning layer.

Covers `resolve_plan`'s determinism, gate resolution (a step's own `gate`
wins over its archetype's `gateContract`), `parse_verdict`'s marker
matching, `run_group`'s join semantics, and `render_plan`'s shape.
Dispatch-level integration and the CLI surface have their own test files.
"""

from __future__ import annotations

import contextvars
import threading

import pytest

from docket.kernel.threads import new_thread
from docket.pipeline.domain import gates as _gates
from docket.pipeline.domain import plan as _orch
from docket.pipeline.domain import spec as _pipeline
from docket.pipeline.domain import step as _step
from docket.teams import roles as _archetypes

SUBJECT = "docket.pipeline.domain.plan"


def _sample_spec() -> _pipeline.PipelineSpec:
    return _pipeline.PipelineSpec(
        name="sample",
        steps=[
            _step.Step(id="plan", role="lead"),
            _step.Step(
                id="fanout",
                parallel=[
                    _step.Step(id="impl-a", agent="demo-implementer"),
                    _step.Step(id="impl-b", agent="demo-implementer-2"),
                ],
            ),
            _step.Step(
                id="review",
                role="reviewer",
                gate=_gates.VerdictGate(pattern=r"^(APPROVE|REJECT)\b", pass_values=["approve"]),
            ),
        ],
    )


def _unit(step_id: str) -> _orch.PlannedUnit:
    return _orch.PlannedUnit(
        step_id=step_id,
        role=None,
        agent=step_id,
        archetype=None,
        member_id=step_id,
        gate=None,
        retries=None,
        timeout=None,
    )


# ── determinism contract ──────────────────────────────────────────────────────


class TestDeterminism:
    def test_same_inputs_produce_identical_plan(self) -> None:
        spec = _sample_spec()
        roster = {"lead": "demo-lead", "reviewer": "demo-reviewer"}
        registry = _archetypes.load_registry()
        first = _orch.resolve_plan(spec, roster, registry=registry)
        second = _orch.resolve_plan(spec, roster, registry=registry)
        assert first == second

    def test_determinism_holds_across_threads(self) -> None:
        spec = _sample_spec()
        roster = {"lead": "demo-lead", "reviewer": "demo-reviewer"}
        registry = _archetypes.load_registry()
        results: list[_orch.ExecutionPlan | None] = [None] * 8

        def _worker(i: int) -> None:
            results[i] = _orch.resolve_plan(spec, roster, registry=registry)

        threads = [new_thread(target=_worker, args=(i,)) for i in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=10)
        assert all(r == results[0] for r in results)

    def test_not_sensitive_to_roster_dict_construction_order(self) -> None:
        spec = _sample_spec()
        registry = _archetypes.load_registry()
        roster_a = {"lead": "demo-lead", "reviewer": "demo-reviewer"}
        roster_b = {"reviewer": "demo-reviewer", "lead": "demo-lead"}
        assert _orch.resolve_plan(spec, roster_a, registry=registry) == _orch.resolve_plan(
            spec, roster_b, registry=registry
        )


# ── resolve_plan ──────────────────────────────────────────────────────────────


class TestResolvePlan:
    def test_role_step_skipped_when_pod_lacks_the_role(self) -> None:
        spec = _sample_spec()
        plan = _orch.resolve_plan(
            spec, {"lead": "demo-lead"}, registry=_archetypes.load_registry()
        )  # no reviewer
        review_node = next(n for n in plan.nodes if n.step_id == "review")
        assert isinstance(review_node, _orch.PlannedUnit)
        assert review_node.skipped is True
        assert review_node.member_id is None
        assert review_node not in plan.runnable_nodes()

    def test_agent_targeted_step_never_skipped(self) -> None:
        spec = _pipeline.PipelineSpec(
            name="s", steps=[_step.Step(id="x", agent="some-agent-not-in-roster")]
        )
        plan = _orch.resolve_plan(spec, {}, registry=_archetypes.load_registry())
        node = plan.nodes[0]
        assert isinstance(node, _orch.PlannedUnit)
        assert node.skipped is False
        assert node.member_id == "some-agent-not-in-roster"

    def test_parallel_group_resolves_each_child(self) -> None:
        spec = _sample_spec()
        plan = _orch.resolve_plan(
            spec,
            {"lead": "demo-lead", "reviewer": "demo-reviewer"},
            registry=_archetypes.load_registry(),
        )
        group = next(n for n in plan.nodes if n.step_id == "fanout")
        assert isinstance(group, _orch.PlannedGroup)
        assert [c.member_id for c in group.children] == ["demo-implementer", "demo-implementer-2"]

    def test_runnable_nodes_preserves_group_and_unit_order(self) -> None:
        spec = _sample_spec()
        plan = _orch.resolve_plan(
            spec,
            {"lead": "demo-lead", "reviewer": "demo-reviewer"},
            registry=_archetypes.load_registry(),
        )
        assert [n.step_id for n in plan.runnable_nodes()] == ["plan", "fanout", "review"]


# ── resolve_gate: the generalization point ───────────────────────────────────


class TestResolveGate:
    def test_steps_own_gate_wins_over_archetype(self) -> None:
        registry = _archetypes.load_registry()
        step = _step.Step(id="s", role="implementer", gate=_gates.ApprovalGate(message="ship?"))
        gate = _orch.resolve_gate(step, registry)
        assert isinstance(gate, _gates.ApprovalGate)

    def test_falls_back_to_archetype_gate_contract_when_step_has_none(self) -> None:
        registry = _archetypes.load_registry()
        step = _step.Step(id="s", role="implementer")  # no gate declared
        gate = _orch.resolve_gate(step, registry)
        assert isinstance(gate, _gates.MechanicalGate)
        assert gate.command is None

    def test_lead_role_with_no_gate_resolves_to_none(self) -> None:
        registry = _archetypes.load_registry()
        step = _step.Step(id="s", role="lead")
        assert _orch.resolve_gate(step, registry) is None

    def test_unknown_archetype_name_and_no_gate_resolves_to_none(self) -> None:
        registry = _archetypes.load_registry()
        step = _step.Step(id="s", agent="some-agent")  # no role/archetype at all
        assert _orch.resolve_gate(step, registry) is None

    def test_starter_archetype_gate_contract_resolves(self) -> None:
        """A step targeting a non-legacy (starter-library) role with no gate of its own still resolves a real gate from that archetype's gateContract — the whole point of generalizing gate resolution."""
        registry = _archetypes.load_registry()
        step = _step.Step(id="s", role="operator")
        gate = _orch.resolve_gate(step, registry)
        assert isinstance(gate, _gates.MechanicalGate)
        assert gate.command is None

    def test_archetype_gate_contract_never_carries_rework(self) -> None:
        """An archetype's gateContract is descriptive marker data only — no rework edge. A pipeline step wanting bounded rework must declare its own VerdictGate with an explicit `rework` edge."""
        registry = _archetypes.load_registry()
        step = _step.Step(id="s", role="reviewer")  # no gate of its own
        gate = _orch.resolve_gate(step, registry)
        assert isinstance(gate, _gates.VerdictGate)
        assert gate.rework is None


# ── parse_verdict ──────────────────────────────────────────────────────────────


class TestParseVerdict:
    def test_the_declared_value_wins_over_the_marker_line(self) -> None:
        gate = _gates.VerdictGate(pattern=r"^(APPROVE|REJECT)\b", pass_values=["approve"])
        assert _orch.parse_verdict(gate, "approve\nfine", "reject") == "reject"

    def test_a_declared_value_the_pattern_refuses_leaves_the_marker(self) -> None:
        gate = _gates.VerdictGate(pattern=r"^(APPROVE|REJECT)\b", pass_values=["approve"])
        assert _orch.parse_verdict(gate, "approve\nfine", "maybe") == "approve"

    def test_case_insensitive_by_default(self) -> None:
        gate = _gates.VerdictGate(pattern=r"^(APPROVE|REJECT)\b", pass_values=["approve"])
        assert _orch.parse_verdict(gate, "approve\nfine") == "approve"

    def test_case_sensitive_gate_respects_case(self) -> None:
        gate = _gates.VerdictGate(
            pattern=r"^(APPROVE|REJECT)\b", pass_values=["APPROVE"], case_sensitive=True
        )
        assert _orch.parse_verdict(gate, "approve\nfine") is None  # wrong case -> unparseable
        assert _orch.parse_verdict(gate, "APPROVE\nfine") == "APPROVE"

    def test_prose_first_line_allows_a_later_marker_line(self) -> None:
        gate = _gates.VerdictGate(pattern=r"^(APPROVE|REJECT)\b", pass_values=["approve"])
        assert _orch.parse_verdict(gate, "not a verdict\nAPPROVE") == "approve"

    def test_leading_blank_lines_are_skipped(self) -> None:
        gate = _gates.VerdictGate(pattern=r"^(APPROVE|REJECT)\b", pass_values=["approve"])
        assert _orch.parse_verdict(gate, "\n\nAPPROVE\nfine") == "approve"


class TestParseVerdictTolerance:
    """The final line is the verdict; markdown decoration and the documented aliases around
    it are tolerated, and the last marker line wins."""

    GATE = _gates.VerdictGate(pattern=r"^\s*(APPROVE|REQUEST-CHANGES)\b", pass_values=["approve"])

    @pytest.mark.parametrize(
        ("output", "expected"),
        [
            ("**APPROVE**", "approve"),
            ("__APPROVE__", "approve"),
            ("# APPROVE", "approve"),
            ("## REQUEST-CHANGES", "request-changes"),
            ("- APPROVE", "approve"),
            ("* APPROVE", "approve"),
            ("> APPROVE", "approve"),
            ("`APPROVE`", "approve"),
            ("Verdict: APPROVE", "approve"),
            ("**Verdict:** APPROVE", "approve"),
            ("verdict: request-changes", "request-changes"),
            ("APPROVE.", "approve"),
            ("**REQUEST-CHANGES**.", "request-changes"),
            ("APPROVED", "approve"),
            ("approved.", "approve"),
            ("**Approved**", "approve"),
            ("REQUEST CHANGES", "request-changes"),
            ("request changes: fix the test", "request-changes"),
            ("Looks fine.\n\n**APPROVE**\n", "approve"),
            ("REQUEST-CHANGES\nthe checklist says APPROVE if green\n- APPROVE", "approve"),
            ("APPROVE\nbut on reflection\nREQUEST-CHANGES", "request-changes"),
            ("REQUEST-CHANGES\nfixed now\nAPPROVE", "approve"),
        ],
    )
    def test_shape_is_parsed(self, output: str, expected: str) -> None:
        assert _orch.parse_verdict(self.GATE, output) == expected

    @pytest.mark.parametrize(
        "output",
        [
            "",
            "   \n\n",
            "looks fine to me",
            "I APPROVE this implementation",
            "Approved by default settings",
            "disapproved",
            "no verdict here **bold**",
            "request changes please",
        ],
    )
    def test_no_marker_stays_unparseable(self, output: str) -> None:
        assert _orch.parse_verdict(self.GATE, output) is None

    def test_a_gate_without_the_built_in_words_ignores_the_aliases(self) -> None:
        gate = _gates.VerdictGate(pattern=r"^\s*(SHIP|HOLD)\b", pass_values=["ship"])
        assert _orch.parse_verdict(gate, "APPROVED") is None
        assert _orch.parse_verdict(gate, "**SHIP**") == "ship"

    def test_case_sensitive_gate_keeps_the_alias_in_the_gates_case(self) -> None:
        gate = _gates.VerdictGate(
            pattern=r"^(APPROVE|REJECT)\b", pass_values=["APPROVE"], case_sensitive=True
        )
        assert _orch.parse_verdict(gate, "**APPROVED**") == "APPROVE"
        assert _orch.parse_verdict(gate, "approved") is None

    def test_other_marker_words_get_the_same_tolerance(self) -> None:
        gate = _gates.VerdictGate(pattern=r"^\s*(PASS|FAIL)\b", pass_values=["pass"])
        assert _orch.parse_verdict(gate, "- PASS: unit\n- FAIL: lint\n\n**PASS**") == "pass"
        assert _orch.parse_verdict(gate, "PASS: unit\n**FAIL**") == "fail"


# ── run_group: bounded pool, join semantics ───────────────────────────────────


class TestRunGroup:
    def test_empty_children_returns_empty_list(self) -> None:
        assert _orch.run_group((), lambda c: c.step_id) == []

    def test_results_preserve_declaration_order_not_completion_order(self) -> None:
        order: list[str] = []
        lock = threading.Lock()
        others_done = threading.Event()

        def _run(unit: _orch.PlannedUnit) -> str:
            if unit.step_id == "c0":
                others_done.wait(5)  # c0 finishes LAST despite being declared first
            with lock:
                order.append(unit.step_id)
                if len(order) == 2:
                    others_done.set()
            return unit.step_id

        children = tuple(_unit(f"c{i}") for i in range(3))
        results = _orch.run_group(children, _run, max_workers=3)
        assert results == ["c0", "c1", "c2"]  # declaration order, not completion order
        assert order[0] != "c0"  # proves c1/c2 actually finished first (real concurrency)

    def test_all_children_are_joined_even_when_one_raises(self) -> None:
        joined: list[str] = []
        lock = threading.Lock()
        all_running = threading.Barrier(3)

        def _run(unit: _orch.PlannedUnit) -> str:
            all_running.wait(5)
            with lock:
                joined.append(unit.step_id)
            if unit.step_id == "c1":
                raise RuntimeError("boom")
            return unit.step_id

        children = tuple(_unit(f"c{i}") for i in range(3))
        with pytest.raises(RuntimeError, match="boom"):
            _orch.run_group(children, _run, max_workers=3)
        assert sorted(joined) == ["c0", "c1", "c2"]  # every child ran to completion

    def test_contextvar_propagates_into_worker_threads(self) -> None:
        probe: contextvars.ContextVar[str] = contextvars.ContextVar("probe", default="")
        token = probe.set("outer-value")
        try:
            seen: list[str] = []
            lock = threading.Lock()

            def _run(unit: _orch.PlannedUnit) -> None:
                with lock:
                    seen.append(probe.get())

            children = tuple(_unit(f"c{i}") for i in range(3))
            _orch.run_group(children, _run, max_workers=3)
        finally:
            probe.reset(token)
        assert seen == ["outer-value", "outer-value", "outer-value"]

    def test_max_workers_is_bounded_by_child_count(self) -> None:
        # A single child never spins up more than one worker (no crash, no
        # over-allocation) -- max_workers is a *cap*, not a fixed pool size.
        assert _orch.run_group((_unit("solo"),), lambda u: u.step_id, max_workers=8) == ["solo"]


# ── render_plan: the one and only `docket pod plan` renderer ────────────


class TestRenderPlan:
    def test_render_plan_shows_every_node_and_gate(self) -> None:
        spec = _sample_spec()
        plan = _orch.resolve_plan(
            spec,
            {"lead": "demo-lead", "reviewer": "demo-reviewer"},
            registry=_archetypes.load_registry(),
        )
        lines = _orch.render_plan(plan).splitlines()
        assert lines[0] == "Pipeline: sample"
        assert [ln.split()[0] for ln in lines[1:]] == ["1.", "2.", "impl-a", "impl-b", "3."]
        assert lines[1].split(None, 2)[1:] == ["plan", "demo-lead (role lead)"]
        assert lines[2].split(None, 2)[1:] == ["fanout", "in parallel"]
        assert lines[3].split() == ["impl-a", "demo-implementer", "(pinned", "agent)"]
        assert lines[4].split() == ["impl-b", "demo-implementer-2", "(pinned", "agent)"]
        assert lines[5].endswith("demo-reviewer (role reviewer)   gate: approve")

    def test_a_pod_without_a_reviewer_renders_the_build_plan_as_three_steps(self) -> None:
        spec = _pipeline.PipelineSpec(
            name="build",
            steps=[
                _step.Step(id="lead", role="lead"),
                _step.Step(id="implementer", role="implementer"),
                _step.Step(
                    id="reviewer",
                    role="reviewer",
                    gate=_gates.VerdictGate(
                        pattern=r"^(APPROVE)\b",
                        pass_values=["approve"],
                        rework=_gates.ReworkEdge(to="implementer"),
                    ),
                ),
            ],
        )
        plan = _orch.resolve_plan(
            spec,
            {"lead": "demo-app-lead", "implementer": "demo-app-implementer"},
            registry=_archetypes.load_registry(),
        )
        text = _orch.render_plan(plan)
        assert text.splitlines()[1:] == [
            "  1. lead        demo-app-lead",
            "  2. implementer demo-app-implementer   gate: its verify command",
            "  -  reviewer    not in this pod: docket pod add reviewer",
        ]
        for old in ("role=", "->", "(unresolved)", "[gate:", "skipped"):
            assert old not in text

    def test_render_plan_flags_a_skipped_step(self) -> None:
        spec = _sample_spec()
        plan = _orch.resolve_plan(
            spec, {"lead": "demo-lead"}, registry=_archetypes.load_registry()
        )  # no reviewer
        text = _orch.render_plan(plan)
        assert "not in this pod: docket pod add reviewer" in text

    def test_every_other_unit_kind_keeps_its_information(self) -> None:
        spec = _pipeline.PipelineSpec(
            name="kinds",
            steps=[
                _step.Step(id="check", run="make test"),
                _step.Step(id="draft", role="writer", model="strong", agent=None),
                _step.Step(id="pinned", agent="demo-writer-2"),
                _step.Step(id="hold", wait="72h"),
                _step.Step(
                    id="probe",
                    wait="1h",
                    until=_step.WaitUntil(run="make ready", every="5m"),
                ),
            ],
        )
        plan = _orch.resolve_plan(
            spec, {"writer": "demo-writer"}, registry=_archetypes.load_registry()
        )
        text = _orch.render_plan(plan)
        assert "check" in text and "run 'make test'   gate: exit code" in text
        assert "demo-writer (role writer)" in text and "model strong" in text
        assert "demo-writer-2" in text
        assert "waits 72h" in text
        assert "waits up to 1h, probing 'make ready' every 5m" in text

    def test_input_step_renders_in_plan(self) -> None:
        spec = _pipeline.PipelineSpec(
            name="with_input",
            steps=[
                _step.Step(id="triage", role="lead"),
                _step.Step(id="ask", input=_step.InputSpec(from_="triage")),
            ],
        )
        plan = _orch.resolve_plan(spec, {"lead": "demo-lead"}, registry=_archetypes.load_registry())
        text = _orch.render_plan(plan)
        assert "2. ask" in text
        assert "asks the operator (from triage)" in text
