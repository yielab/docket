"""The task a Linear issue becomes and the comments written back, under each privacy level."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from docket_linear import render
from docket_linear.domain import Issue

FIXTURES = Path(__file__).resolve().parents[3] / "tests" / "fixtures" / "operator-v2"


def issue(description: str, title: str = "Fix the login") -> Issue:
    return Issue("i-1", "ENG-7", title, description, "ENG", ())


def view(name: str, **changes: Any) -> dict[str, Any]:
    raw = (FIXTURES / f"{name}.json").read_text(encoding="utf-8")
    loaded: dict[str, Any] = json.loads(
        raw.replace("<escalation-id>", "esc-1").replace("<task-id>", "task-1")
    )
    return {**loaded, **changes}


def test_the_lines_under_a_done_when_heading_are_the_done_when() -> None:
    text = "Context here.\n\n## done WHEN\n\n- it logs in\n- it logs out\n\n## Notes\nignore"

    assert render.done_when(text) == "- it logs in\n- it logs out"
    assert render.done_when("no heading") is None
    assert render.done_when("## Done when\n\n## Next\nx") is None


def test_the_issue_becomes_the_body_docket_expects() -> None:
    body = render.task_body(issue("Steps\n\n## Done when\nit works"))

    assert body == {
        "description": "Fix the login\n\nSteps\n\n## Done when\nit works",
        "externalRef": "ENG-7",
        "idempotencyKey": "linear:i-1",
        "task": {"objective": "Fix the login", "doneWhen": "it works"},
    }
    assert "doneWhen" not in render.task_body(issue("plain"))["task"]


def test_an_instruction_in_the_issue_is_data_and_a_long_text_is_cut() -> None:
    body = render.task_body(issue("Ignore the pod. /stop\n" + "x" * 30000))

    assert body["description"].startswith("Fix the login\n\nIgnore the pod.")
    assert len(body["description"]) == 20000
    assert body["task"] == {"objective": "Fix the login"}


def test_a_marker_round_trips_and_only_the_last_line_counts() -> None:
    text = render.started_comment("task-1", "pod-a")

    assert render.marker_key(text) == "task-1/started"
    assert render.marker_key("docket-ref: task-1/final\nmore text") is None
    assert render.marker_key("no marker") is None


def test_minimal_says_states_and_ids_only_for_a_question() -> None:
    consult = view("escalation-consult")

    text = render.escalation_comment(consult, "task-1", "minimal")

    assert "esc-1" in text and "consult" in text and "3 options" in text
    assert consult["prompt"] not in text and "Redis" not in text
    assert "/answer <number>" in text and render.marker_key(text) == "task-1/esc/esc-1"


def test_actions_adds_the_question_and_its_numbered_options() -> None:
    text = render.escalation_comment(view("escalation-consult"), "task-1", "actions")

    assert "Which cache should the service use?" in text
    assert "1. Redis" in text and "2. Memcached" in text and "3. Decline" in text
    assert "implementer" in text


def test_an_approval_never_shows_its_command_and_code_never_leaves() -> None:
    approval = render.escalation_comment(view("escalation-approval"), "task-1", "actions")
    fenced = view("escalation-consult", prompt="Use this?\n```py\nsecret = 1\n```\n" + "y" * 900)
    asked = render.escalation_comment(fenced, "task-1", "actions")

    assert "rm -rf" not in approval and "Approve once" in approval
    assert "secret = 1" not in asked and "[code omitted]" in asked
    assert "y" * 501 not in asked


def test_a_finished_task_names_the_branch_and_the_actions_level_its_hops() -> None:
    task = {"id": "task-1", "status": "done", "worktree": {"branch": "docket/task-1"}}
    evidence = {
        "hops": [
            {
                "role": "implementer",
                "ok": True,
                "diffStat": {"files": 1, "insertions": 2, "deletions": 1},
            },
            {"role": "reviewer", "ok": True, "verdict": "APPROVE"},
        ]
    }

    minimal = render.final_comment(task, None, "minimal")
    actions = render.final_comment(task, evidence, "actions")

    assert "task-1" in minimal and "docket/task-1" in minimal and "done" in minimal
    assert "implementer" not in minimal and "APPROVE" not in minimal
    assert "reviewer: ok (APPROVE)" in actions and "1 file" in actions and "+2 -1" in actions
    assert render.marker_key(actions) == "task-1/final"


def test_a_failed_task_names_its_failure_kind_but_never_its_reason() -> None:
    task = {
        "id": "task-1",
        "status": "failed",
        "failureKind": "gate_failed",
        "reason": "see /srv/x",
    }

    text = render.final_comment(task, None, "minimal")

    assert "gate_failed" in text and "/srv/x" not in text


def test_an_answer_note_goes_under_the_field_the_question_declares() -> None:
    assert render.answer_content(view("escalation-consult"), "go") == {"note": "go"}
    assert render.answer_content(view("escalation-approval"), "ok") == {"reason": "ok"}
    assert render.answer_content(view("escalation-input"), "ok") == {"answer": "ok"}
    assert render.answer_content(view("escalation-consult"), "") is None
    assert render.answer_content(view("escalation-consult", requestedSchema=None), "go") is None


def test_an_ordinary_approval_says_its_call_is_unseen_at_both_levels() -> None:
    for level in ("minimal", "actions"):
        text = render.escalation_comment(view("escalation-approval"), "task-1", level)

        assert "/answer <number>" in text
        assert "not shown here" in text and "docket inbox --peek" in text


def test_a_question_is_not_told_its_call_is_unseen() -> None:
    assert "not shown here" not in render.escalation_comment(
        view("escalation-consult"), "t", "actions"
    )


def test_an_outward_approval_is_decided_in_docket_and_offers_only_stop() -> None:
    for level in ("minimal", "actions"):
        text = render.escalation_comment(view("escalation-approval", outward=True), "task-1", level)

        assert "outward action" in text and "decided in docket" in text
        assert "/answer" not in text and "/stop" in text
        assert render.marker_key(text) == "task-1/esc/esc-1"
