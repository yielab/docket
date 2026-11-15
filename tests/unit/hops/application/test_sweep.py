"""``sweep``'s check of whether a pipeline can run with the variables a caller supplied."""

from __future__ import annotations

from docket.hops.application import sweep as _sweep
from docket.pipeline.domain import spec as _pipeline

SUBJECT = "docket.hops.application.sweep"

_PIPELINE = """name: triage
variables:
  TICKET:
    required: true
steps:
  - plan: lead
    instructions: "Triage ticket ${TICKET}."
"""


def _spec() -> _pipeline.PipelineSpec:
    spec = _pipeline.load_pipeline(_PIPELINE, roles=["lead"]).spec
    assert spec is not None
    return spec


class TestUnsuppliedVariables:
    def test_a_required_variable_left_out_is_named(self) -> None:
        reason = _sweep._unsupplied_variables(_spec(), {})

        assert reason is not None and "TICKET" in reason

    def test_a_supplied_variable_lets_the_pipeline_run(self) -> None:
        assert _sweep._unsupplied_variables(_spec(), {"TICKET": "E2E-42"}) is None
