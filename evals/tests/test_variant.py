"""SUBJECT: evals/evaluator/variant.py -- the team variants: the solo-gate pipeline a task is put
under, the refusals before a run, and how a record names its variant."""

from __future__ import annotations

from typing import Any

import pytest
import yaml  # type: ignore[import-untyped]

from evals.evaluator.task import Task, load_task
from evals.evaluator.variant import (
    VariantError,
    check_variant,
    pipeline_for,
    variant_of,
)
from evals.tests.conftest import TaskBuilder

OWN = """name: own
steps:
  - plan: lead
  - implement: implementer
    verify: "sh checks/verify.sh"
    until: verify
    max: 2
  - review: reviewer
    verdict: [APPROVE, REQUEST-CHANGES]
"""
OWN_DICT_GATE = """name: own
steps:
  - implement: implementer
    verify: {command: "pytest -q", timeout: 90}
"""
OWN_NO_GATE = """name: own
steps:
  - plan: lead
  - implement: implementer
"""
OWN_REVIEW_ONLY = """name: own
steps:
  - review: reviewer
    verdict: [APPROVE, REQUEST-CHANGES]
"""


def _task(make_task: TaskBuilder, own: str | None = None, **overrides: Any) -> Task:
    if own is not None:
        overrides["pipeline"] = "pipeline.yaml"
    path = make_task(**overrides)
    if own is not None:
        (path / "pipeline.yaml").write_text(own, encoding="utf-8")
    return load_task(path)


def _solo(verify: Any) -> dict[str, Any]:
    return {"name": "solo-gate", "steps": [{"implement": "implementer", "verify": verify}]}


def test_a_record_with_no_variant_is_read_as_the_default_team() -> None:
    assert variant_of({"task": "a@1"}) == "team"
    assert variant_of({"task": "a@1", "variant": "solo-gate"}) == "solo-gate"


@pytest.mark.parametrize(
    ("own", "verify"),
    [
        (None, True),
        (OWN_NO_GATE, True),
        (OWN, "sh checks/verify.sh"),
        (OWN_DICT_GATE, {"command": "pytest -q", "timeout": 90}),
    ],
    ids=["no-pipeline", "no-own-gate", "own-command", "own-command-with-timeout"],
)
def test_solo_gate_is_one_implementer_step_carrying_the_tasks_own_verify(
    make_task: TaskBuilder, own: str | None, verify: Any
) -> None:
    task = _task(make_task, own)

    text = pipeline_for(task, "solo-gate")

    assert text is not None and yaml.safe_load(text) == _solo(verify)


@pytest.mark.parametrize("variant", ["team", "team-cross"])
def test_the_team_variants_keep_the_tasks_own_pipeline_or_none(
    make_task: TaskBuilder, variant: str
) -> None:
    assert pipeline_for(_task(make_task, OWN), variant) == OWN
    assert pipeline_for(_task(make_task, None, task_id="plain"), variant) is None


def test_solo_gate_refuses_a_task_with_no_implementer_step_naming_it(
    make_task: TaskBuilder,
) -> None:
    judge = _task(make_task, OWN_REVIEW_ONLY, task_id="judge")
    respond = _task(
        make_task,
        None,
        task_id="answer",
        shape="respond",
        pod={"blueprint": "respond", "isolation": False},
    )

    for task in (judge, respond):
        with pytest.raises(VariantError, match=task.id):
            check_variant([task], "solo-gate", "")
    check_variant([judge, respond], "team", "")


def test_the_flags_must_agree_with_the_variant(make_task: TaskBuilder) -> None:
    task = _task(make_task)

    check_variant([task], "team-cross", "second-model")
    for variant, reviewer in [
        ("team-cross", ""),
        ("team", "second-model"),
        ("solo-gate", "second-model"),
        ("duo", ""),
    ]:
        with pytest.raises(VariantError):
            check_variant([task], variant, reviewer)
