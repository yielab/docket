"""A ``check`` step: its short form, the keys it refuses, the queries it refuses, its routes and its
plan. See specs/functional/pipeline-format.spec.md ("Records-check steps")."""

from __future__ import annotations

import pytest
from tests.support.roles import ROLE_NAMES

from docket.pipeline.domain import plan as _orch
from docket.pipeline.domain.spec import load_pipeline
from docket.pipeline.domain.step import Step
from docket.teams import roles as _archetypes

SUBJECT = "docket.pipeline.domain.step"

_QUERY = "SELECT ref FROM entries WHERE amount IS NULL"


def _loaded(steps: str) -> tuple[object, list[str]]:
    result = load_pipeline(f"name: p\nsteps:\n{steps}", roles=ROLE_NAMES)
    return result.spec, result.errors


def _refusal(steps: str) -> str:
    """The refusals loading *steps* gives, joined; the steps must not load."""
    spec, errors = _loaded(steps)
    assert spec is None, "expected a validation error"
    return "; ".join(errors)


def _check_step(extra: str = "") -> str:
    return (
        "  - capture: analyst\n"
        f'  - complete: {{check: "{_QUERY}", message: "entries with no amount"{extra}}}\n'
        "  - report: writer\n"
    )


class TestShape:
    def test_the_short_form_carries_the_query_and_the_message(self) -> None:
        spec, errors = _loaded(_check_step())
        assert errors == []
        step = spec.steps[1]  # type: ignore[attr-defined]
        assert (step.id, step.check, step.message) == ("complete", _QUERY, "entries with no amount")
        assert step.role is None and step.agent is None

    def test_a_route_on_each_label_loads(self) -> None:
        spec, errors = _loaded(_check_step(", on: {fail: {goto: capture, max: 1}, pass: report}"))
        assert errors == []
        assert spec is not None

    @pytest.mark.parametrize(
        "field", ["role: analyst", "run: ls", "retries: 1", "timeout: 5", "model: cheap"]
    )
    def test_a_field_of_another_step_kind_is_refused_by_name(self, field: str) -> None:
        text = _refusal(
            f'  - capture: analyst\n  - complete: {{check: "{_QUERY}", {field}}}\n'
            "  - report: writer\n"
        )
        assert "complete" in text
        assert field.split(":", maxsplit=1)[0] in text

    def test_a_message_without_a_query_is_refused(self) -> None:
        with pytest.raises(ValueError, match="'message' needs 'check'"):
            Step(id="a", role="writer", message="hi")

    def test_an_on_key_other_than_pass_or_fail_is_refused(self) -> None:
        text = _refusal(_check_step(", on: {answered: stop}"))
        assert "complete" in text
        assert "pass" in text and "fail" in text

    def test_a_check_in_a_parallel_group_is_refused(self) -> None:
        text = _refusal(
            "  - capture: analyst\n"
            f'  - both: {{parallel: [{{a: writer}}, {{b: {{check: "{_QUERY}"}}}}]}}\n'
        )
        assert "b" in text


class TestRefusedQueries:
    @pytest.mark.parametrize(
        ("query", "reason"),
        [
            ("UPDATE entries SET amount = 1", "SELECT"),
            ("SELECT 1; SELECT 2", "one statement"),
            ("", "empty"),
            ("PRAGMA table_info(entries)", "SELECT"),
            ("ATTACH DATABASE 'x' AS x", "SELECT"),
        ],
    )
    def test_each_names_the_step_and_the_reason(self, query: str, reason: str) -> None:
        text = _refusal(
            f'  - capture: analyst\n  - complete: {{check: "{query}"}}\n  - report: writer\n'
        )
        assert "step 'complete'" in text
        assert reason in text


class TestPlan:
    def test_the_plan_unit_carries_the_query_and_needs_no_member(self) -> None:
        spec, errors = _loaded(_check_step())
        assert errors == []
        plan = _orch.resolve_plan(
            spec,  # type: ignore[arg-type]
            {"analyst": "p-analyst", "writer": "p-writer"},
            registry=_archetypes.load_registry(),
        )
        unit = plan.nodes[1]
        assert isinstance(unit, _orch.PlannedUnit)
        assert (unit.check, unit.check_message) == (_QUERY, "entries with no amount")
        assert unit.member_id is None and unit.skipped is False and unit.gate is None

    def test_the_plan_renders_the_query(self) -> None:
        spec, _ = _loaded(_check_step())
        plan = _orch.resolve_plan(
            spec,  # type: ignore[arg-type]
            {"analyst": "p-analyst", "writer": "p-writer"},
            registry=_archetypes.load_registry(),
        )
        line = next(row for row in _orch.render_plan(plan).splitlines() if "complete" in row)
        assert f"checks records: {_QUERY!r}" in line
        assert "no row" in line
