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
from evals.tests.conftest import CHECKED_POD, TaskBuilder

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
OWN_DEFERRED_GATE = """name: own
steps:
  - implement: implementer
    verify: true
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
    ("own", "pod", "verify"),
    [
        (None, CHECKED_POD, True),
        (OWN_NO_GATE, CHECKED_POD, True),
        (OWN_DEFERRED_GATE, CHECKED_POD, True),
        (OWN, None, "sh checks/verify.sh"),
        (OWN, CHECKED_POD, "sh checks/verify.sh"),
        (OWN_DICT_GATE, None, {"command": "pytest -q", "timeout": 90}),
    ],
    ids=[
        "pod-check",
        "pod-check-under-an-ungated-step",
        "pod-check-under-a-deferring-step",
        "own-command",
        "own-command-over-the-pod-check",
        "own-command-with-timeout",
    ],
)
def test_solo_gate_is_one_implementer_step_carrying_the_tasks_public_check(
    make_task: TaskBuilder, own: str | None, pod: dict[str, Any] | None, verify: Any
) -> None:
    task = _task(make_task, own, **({"pod": pod} if pod else {}))

    text = pipeline_for(task, "solo-gate")

    assert text is not None and yaml.safe_load(text) == _solo(verify)


def test_solo_gate_refuses_every_task_with_no_public_check_naming_each(
    make_task: TaskBuilder,
) -> None:
    bare = _task(make_task, None, task_id="bare")
    ungated = _task(make_task, OWN_NO_GATE, task_id="ungated")
    deferring = _task(make_task, OWN_DEFERRED_GATE, task_id="deferring")
    checked = _task(make_task, None, task_id="checked", pod=CHECKED_POD)

    with pytest.raises(VariantError) as refused:
        check_variant([bare, checked, ungated, deferring], "solo-gate", "")

    message = str(refused.value)
    assert all(name in message for name in ("bare", "ungated", "deferring"))
    assert "checked" not in message and "public check" in message
    check_variant([bare, checked, ungated, deferring], "team", "")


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
    task = _task(make_task, pod=CHECKED_POD)

    check_variant([task], "team-cross", "second-model")
    for variant, reviewer in [
        ("team-cross", ""),
        ("team", "second-model"),
        ("solo-gate", "second-model"),
        ("duo", ""),
    ]:
        with pytest.raises(VariantError):
            check_variant([task], variant, reviewer)
