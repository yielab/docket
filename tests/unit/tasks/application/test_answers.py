"""`tasks/application/answers.py::answers_of` -- a resolved question is an entry a hop's prompt
renders, and one that chose an option carries the label the escalation offered."""

from __future__ import annotations

from typing import Any

from tests.support.approvals import escalation_record

from docket.kernel.operator_contract import Escalation, Resolution
from docket.platform import write_escalation
from docket.tasks.application import answers as _answers
from docket.tasks.domain.task import TaskRecord

SUBJECT = "docket.tasks.application.answers"

_OPTIONS = [
    {"id": "a", "label": "Use Redis", "description": "fast"},
    {"id": "b", "label": "Use the cache", "description": "simple"},
    {"id": "decline", "label": "Decline", "description": "decide yourself"},
]


def _resolved(option_id: str | None, content: dict[str, Any] | None = None) -> Escalation:
    return write_escalation(
        escalation_record(
            kind="consult",
            prompt="Which store?",
            options=_OPTIONS,
            state="resolved",
            resolution=Resolution(
                option_id=option_id, content=content, by="me", channel="cli", at="2026-10-25T10:00Z"
            ),
        )
    )


def _task_of(*escalations: Escalation) -> TaskRecord:
    return TaskRecord.model_validate(
        {"id": "task-1", "description": "d", "escalations": [e.id for e in escalations]}
    )


class TestOptionLabel:
    def test_an_answer_that_chose_an_option_carries_its_label(self) -> None:
        (answer,) = _answers.answers_of(_task_of(_resolved("b")))

        assert (answer.option_id, answer.option_label) == ("b", "Use the cache")

    def test_a_declined_answer_names_no_option(self) -> None:
        (answer,) = _answers.answers_of(_task_of(_resolved("decline")))

        assert (answer.action, answer.option_id, answer.option_label) == ("decline", None, None)

    def test_an_answer_with_text_only_has_no_label(self) -> None:
        (answer,) = _answers.answers_of(_task_of(_resolved(None, {"answer": "ap-dune-4"})))

        assert (answer.option_id, answer.option_label) == (None, None)
