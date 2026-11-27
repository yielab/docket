"""The poll loop against a fake Linear and a fake docket: the behaviours a team relies on."""

from __future__ import annotations

import json
from collections.abc import Callable

import pytest
from docket_linear.state import State
from rig import LISTED, STRANGER, Rig
from tests.support.docket_fake import fixture
from tests.support.linear_fake import FakeIssue

MakeRig = Callable[..., Rig]
QUESTION = "Which cache should the service use?"


class Crash(BaseException):
    """A process death between an effect and the write of the state file."""


class DyingState(State):
    """A state whose save raises ``Crash`` on its n-th call, as a killed process would."""

    def __init__(self, inner: State, dies_on: int) -> None:
        super().__init__(inner.path)
        self.issues = inner.issues
        self.saves = 0
        self.dies_on = dies_on

    def save(self) -> None:
        self.saves += 1
        if self.saves == self.dies_on:
            raise Crash
        super().save()


def handed_over(rig: Rig, description: str = "Make the cache work") -> FakeIssue:
    issue = rig.linear.add_issue("ENG-7", "Add a cache", description)
    rig.linear.say(issue, LISTED, "/start")
    return issue


def comments(rig: Rig, issue: FakeIssue) -> list[str]:
    return rig.linear.own_comments(issue)


def test_an_issue_labelled_but_never_started_creates_nothing(make_rig: MakeRig) -> None:
    rig = make_rig()
    issue = rig.linear.add_issue("ENG-1", "t")
    rig.linear.say(issue, STRANGER, "/start")
    rig.linear.say(issue, None, "/start")
    rig.linear.say(issue, LISTED, "please /start this")

    assert rig.poll() == []

    assert rig.docket.posted("/tasks") == [] and comments(rig, issue) == []


def test_a_listed_start_creates_one_task_with_the_issue_as_its_body(make_rig: MakeRig) -> None:
    rig = make_rig()
    issue = handed_over(rig, "Steps\n\n## Done when\nit is cached")

    rig.poll()

    (body,) = rig.docket.posted("/tasks/pod-a")
    assert body["idempotencyKey"] == f"linear:{issue.id}" and body["externalRef"] == "ENG-7"
    assert body["task"] == {"objective": "Add a cache", "doneWhen": "it is cached"}
    assert body["description"].startswith("Add a cache\n\nSteps")
    (started,) = comments(rig, issue)
    assert "task-1" in started and "pod-a" in started


def test_the_same_issue_polled_twice_is_one_task_and_one_comment(make_rig: MakeRig) -> None:
    rig = make_rig()
    issue = handed_over(rig)

    for _ in range(3):
        rig.poll()

    assert len(rig.docket.posted("/tasks/pod-a")) == 1 and len(rig.docket.tasks) == 1
    assert len(comments(rig, issue)) == 1


def test_a_waiting_question_is_one_comment_however_often_it_is_polled(make_rig: MakeRig) -> None:
    rig = make_rig()
    issue = handed_over(rig)
    rig.poll()
    rig.docket.ask("task-1")

    for _ in range(4):
        rig.poll()

    waiting = [c for c in comments(rig, issue) if "esc-1" in c]
    assert len(waiting) == 1 and len(comments(rig, issue)) == 2


def test_a_listed_answer_posts_the_option_the_number_names_with_the_actor(
    make_rig: MakeRig,
) -> None:
    rig = make_rig()
    issue = handed_over(rig)
    rig.poll()
    rig.docket.ask("task-1")
    rig.poll()

    rig.linear.say(issue, LISTED, "/answer 2 smaller is fine")
    rig.poll()
    rig.poll()

    (posted,) = rig.docket.posted("/escalations/")
    assert posted == {
        "optionId": "memcached",
        "content": {"note": "smaller is fine"},
        "actor": f"linear:{LISTED}",
    }
    assert rig.docket.escalations["esc-1"]["state"] == "resolved"


def test_the_same_answer_from_an_unlisted_user_posts_nothing(make_rig: MakeRig) -> None:
    rig = make_rig()
    issue = handed_over(rig)
    rig.poll()
    rig.docket.ask("task-1")
    rig.poll()

    rig.linear.say(issue, STRANGER, "/answer 1")
    rig.linear.say(issue, None, "/answer 1")
    rig.linear.say(issue, STRANGER, "/stop")
    rig.poll()

    assert rig.docket.posted("/escalations/") == [] and rig.docket.posted("/tasks/pod-a/") == []
    assert rig.docket.escalations["esc-1"]["state"] == "pending"


def test_an_answer_written_before_its_question_was_announced_does_nothing(
    make_rig: MakeRig,
) -> None:
    rig = make_rig()
    issue = handed_over(rig)
    rig.poll()
    rig.docket.ask("task-1")
    rig.linear.say(issue, LISTED, "/answer 1")

    rig.poll()
    rig.poll()

    assert rig.docket.posted("/escalations/") == []
    assert rig.docket.escalations["esc-1"]["state"] == "pending"


def test_an_option_that_does_not_exist_does_nothing_and_is_not_retried(make_rig: MakeRig) -> None:
    rig = make_rig()
    issue = handed_over(rig)
    rig.poll()
    rig.docket.ask("task-1")
    rig.poll()

    rig.linear.say(issue, LISTED, "/answer 9")
    rig.poll()
    rig.poll()

    assert rig.docket.posted("/escalations/") == []


def test_a_listed_stop_cancels_the_task_and_the_last_comment_says_so(make_rig: MakeRig) -> None:
    rig = make_rig()
    issue = handed_over(rig)
    rig.poll()

    rig.linear.say(issue, LISTED, "/stop")
    rig.poll()

    assert rig.docket.posted("/tasks/pod-a/task-1/cancel") == [
        {"actor": f"linear:{LISTED}", "reason": "stopped from Linear"}
    ]
    assert "stopped" in comments(rig, issue)[-1] and "task-1" in comments(rig, issue)[-1]


def test_minimal_never_writes_the_question_and_actions_does(make_rig: MakeRig) -> None:
    texts = {}
    for level in ("minimal", "actions"):
        rig = make_rig(level)
        issue = handed_over(rig)
        rig.poll()
        rig.docket.ask("task-1")
        rig.poll()
        texts[level] = "\n".join(comments(rig, issue))

    assert QUESTION not in texts["minimal"] and "Redis" not in texts["minimal"]
    assert "esc-1" in texts["minimal"] and "3 options" in texts["minimal"]
    assert QUESTION in texts["actions"] and "1. Redis" in texts["actions"]


def test_a_finished_task_ends_with_the_branch_and_is_then_left_alone(make_rig: MakeRig) -> None:
    rig = make_rig()
    issue = handed_over(rig)
    rig.poll()
    rig.docket.set_task("task-1", status="done", worktree={"branch": "docket/task-1"})

    rig.poll()
    seen = len(rig.docket.calls)
    rig.poll()

    assert "docket/task-1" in comments(rig, issue)[-1] and len(comments(rig, issue)) == 2
    assert [c for c in rig.docket.calls[seen:] if c[1].startswith("/tasks/pod-a/task-1")] == []


def test_a_failed_task_names_its_failure_kind(make_rig: MakeRig) -> None:
    rig = make_rig()
    issue = handed_over(rig)
    rig.poll()
    rig.docket.set_task("task-1", status="failed", failureKind="gate_failed", reason="secret path")

    rig.poll()

    assert "gate_failed" in comments(rig, issue)[-1]
    assert "secret path" not in comments(rig, issue)[-1]


def test_a_comment_by_another_user_with_a_marker_does_not_hide_ours(make_rig: MakeRig) -> None:
    rig = make_rig()
    issue = handed_over(rig)
    rig.linear.say(issue, STRANGER, "docket-ref: task-1/started")

    rig.poll()

    assert len(comments(rig, issue)) == 1


def test_a_linear_rate_limit_writes_nothing_and_the_next_poll_goes_on(make_rig: MakeRig) -> None:
    rig = make_rig()
    issue = handed_over(rig)
    limited = {"errors": [{"message": "x", "extensions": {"code": "RATELIMITED"}}]}
    rig.linear.fail_next(429, limited, {"Retry-After": "1"})

    with pytest.raises(Exception, match="rate"):
        rig.poll()

    assert not rig.state_path.exists() and rig.docket.calls == []
    rig.poll()
    assert len(rig.docket.tasks) == 1 and len(comments(rig, issue)) == 1


def test_a_docket_error_keeps_the_cursor_and_the_next_poll_retries(make_rig: MakeRig) -> None:
    rig = make_rig()
    issue = handed_over(rig)
    rig.poll()
    rig.docket.ask("task-1")
    rig.docket.fail_next("GET /escalations?", 503)

    errors = rig.poll()
    assert len(errors) == 1 and "503" in errors[0] and len(comments(rig, issue)) == 1

    assert rig.poll() == []
    assert len([c for c in comments(rig, issue) if "esc-1" in c]) == 1


def test_a_failed_task_create_is_retried_and_one_bad_issue_does_not_stop_the_rest(
    make_rig: MakeRig,
) -> None:
    rig = make_rig()
    first = handed_over(rig)
    second = rig.linear.add_issue("ENG-8", "Second")
    rig.linear.say(second, LISTED, "/start")
    rig.docket.fail_next("POST /tasks/pod-a", 503)

    errors = rig.poll()
    assert len(errors) == 1 and len(rig.docket.tasks) == 1

    assert rig.poll() == []
    assert len(rig.docket.tasks) == 2
    assert len(comments(rig, first)) == 1 and len(comments(rig, second)) == 1


@pytest.mark.parametrize("dies_on", [1, 2])
def test_a_crash_between_an_effect_and_its_record_repeats_nothing(
    make_rig: MakeRig, dies_on: int
) -> None:
    rig = make_rig()
    issue = handed_over(rig)
    dying = DyingState(State.load(rig.state_path), dies_on)

    with pytest.raises(Crash):
        rig.poller(dying).poll_once()
    rig.poll()
    rig.poll()

    assert len(rig.docket.tasks) == 1 and len(rig.docket.posted("/tasks/pod-a")) in (1, 2)
    assert len(comments(rig, issue)) == 1


def test_the_state_file_survives_a_restart_and_holds_no_secret(make_rig: MakeRig) -> None:
    rig = make_rig()
    handed_over(rig)
    rig.poll()

    stored = json.dumps(json.loads(rig.state_path.read_text(encoding="utf-8")))

    assert "task-1" in stored and rig.config.linear_key not in stored
    assert rig.config.docket_token not in stored


def test_a_blocked_task_is_announced_once(make_rig: MakeRig) -> None:
    rig = make_rig()
    issue = handed_over(rig)
    rig.poll()
    rig.docket.set_task("task-1", status="blocked", failureKind="budget")

    rig.poll()
    rig.poll()

    blocked = [c for c in comments(rig, issue) if "blocked" in c]
    assert len(blocked) == 1 and "budget" in blocked[0]


def test_an_approval_is_answered_by_its_number_like_any_question(make_rig: MakeRig) -> None:
    rig = make_rig()
    issue = handed_over(rig)
    rig.poll()
    rig.docket.ask("task-1", "escalation-approval")
    rig.poll()

    rig.linear.say(issue, LISTED, "/answer 3 not this one")
    rig.poll()

    (posted,) = rig.docket.posted("/escalations/")
    assert posted["optionId"] == "deny" and posted["content"] == {"reason": "not this one"}


def test_the_fixtures_the_fake_serves_are_the_captured_bodies() -> None:
    assert fixture("escalation-consult")["prompt"] == QUESTION


def test_an_outward_approval_is_never_answered_from_linear(make_rig: MakeRig) -> None:
    rig = make_rig()
    issue = handed_over(rig)
    rig.poll()
    rig.docket.ask("task-1", "escalation-approval")
    rig.docket.escalations["esc-1"]["outward"] = True
    rig.poll()

    rig.linear.say(issue, LISTED, "/answer 1")
    rig.poll()
    rig.poll()

    waiting = [c for c in comments(rig, issue) if "esc-1" in c]
    assert len(waiting) == 1 and "/answer" not in waiting[0]
    assert rig.docket.posted("/escalations/") == []
    assert rig.docket.escalations["esc-1"]["state"] == "pending"
