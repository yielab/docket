"""The two HTTP clients, against the fake servers they are written for."""

from __future__ import annotations

import pytest
from docket_linear.docket_api import DocketClient, DocketError
from docket_linear.linear import LinearClient, LinearError, RateLimited
from tests.support.docket_fake import FakeDocket
from tests.support.linear_fake import VIEWER, FakeLinear


def test_linear_is_called_with_the_raw_key_and_the_viewer_is_read() -> None:
    with FakeLinear() as fake:
        client = LinearClient(fake.url, fake.key)

        assert client.viewer_id() == VIEWER
        assert [r["authorization"] for r in fake.requests] == [fake.key]


def test_candidates_follow_every_page_and_filter_by_team_label_and_state() -> None:
    with FakeLinear(page_size=2) as fake:
        for n in range(5):
            fake.add_issue(f"ENG-{n}", "t")
        fake.add_issue("ENG-9", "other label", labels=("bug",))
        fake.add_issue("OPS-1", "other team", team="OPS")
        fake.add_issue("ENG-10", "done", state_type="completed")

        ids = LinearClient(fake.url, fake.key).candidate_ids(["ENG"], "docket")

        assert ids == [f"issue-ENG-{n}" for n in range(5)]
        assert fake.count("$filter") == 3


def test_issues_come_with_all_their_comments_in_order_across_pages() -> None:
    with FakeLinear(page_size=2) as fake:
        issue = fake.add_issue("ENG-1", "t", "body")
        for n in range(5):
            fake.say(issue, "u-1", f"c{n}")
        fake.say(issue, None, "from an app")

        (found,) = LinearClient(fake.url, fake.key).issues([issue.id])

        assert [c.body for c in found.comments] == ["c0", "c1", "c2", "c3", "c4", "from an app"]
        assert found.comments[-1].user_id is None and found.team_key == "ENG"
        assert (found.identifier, found.title, found.description) == ("ENG-1", "t", "body")


def test_a_comment_is_created_and_its_time_returned() -> None:
    with FakeLinear() as fake:
        issue = fake.add_issue("ENG-1", "t")

        made = LinearClient(fake.url, fake.key).post_comment(issue.id, "hello")

        assert fake.own_comments(issue) == ["hello"]
        assert made.created_at and made.user_id == VIEWER


def test_a_429_is_a_rate_limit_with_its_wait_and_other_errors_are_errors() -> None:
    with FakeLinear() as fake:
        client = LinearClient(fake.url, fake.key)
        limited = {"errors": [{"message": "slow", "extensions": {"code": "RATELIMITED"}}]}
        fake.fail_next(429, limited, {"Retry-After": "7"})
        with pytest.raises(RateLimited) as limit:
            client.viewer_id()
        fake.fail_next(503)
        with pytest.raises(LinearError, match="503"):
            client.viewer_id()
        fake.fail_next(200, {"errors": [{"message": "no such thing"}]})
        with pytest.raises(LinearError, match="no such thing"):
            client.viewer_id()
        fake.fail_next(400, limited)
        with pytest.raises(RateLimited):
            client.viewer_id()

    assert limit.value.retry_after == 7


def test_a_400_or_401_with_an_errors_body_keeps_linears_reason() -> None:
    """A real workspace answers a bad query with HTTP 400 and a bad key with 401, each with `errors`."""
    with FakeLinear() as fake:
        client = LinearClient(fake.url, fake.key)
        bad_query = {
            "errors": [
                {
                    "message": 'Cannot query field "nosuch" on type "User".',
                    "extensions": {"code": "GRAPHQL_VALIDATION_FAILED"},
                }
            ]
        }
        fake.fail_next(400, bad_query)
        with pytest.raises(LinearError, match=r"HTTP 400: Cannot query field \"nosuch\""):
            client.viewer_id()
        fake.fail_next(401, {"errors": [{"message": "Authentication required"}]})
        with pytest.raises(LinearError, match="HTTP 401: Authentication required"):
            client.viewer_id()


def test_a_wrong_key_never_shows_up_in_the_error() -> None:
    with FakeLinear() as fake, pytest.raises(LinearError) as caught:
        LinearClient(fake.url, "lin_api_wrong").viewer_id()

    assert "lin_api_wrong" not in str(caught.value)


def test_docket_is_called_with_the_bearer_token() -> None:
    with FakeDocket() as fake:
        client = DocketClient(fake.url, fake.token)

        assert client.api_version() == 6
        task_id, created = client.create_task("pod-a", {"description": "d", "idempotencyKey": "k"})
        again = client.create_task("pod-a", {"description": "d", "idempotencyKey": "k"})
        assert (created, again) == (True, (task_id, False))
        assert client.task("pod-a", task_id)["id"] == task_id
        with pytest.raises(DocketError, match="401"):
            DocketClient(fake.url, "wrong").task("pod-a", task_id)


def test_a_refused_answer_or_cancel_is_a_stale_result_not_an_error() -> None:
    with FakeDocket() as fake:
        client = DocketClient(fake.url, fake.token)
        task_id, _ = client.create_task("pod-a", {"description": "d"})
        esc = fake.ask(task_id)

        assert client.answer(esc, "redis", None, "linear:u-1") is True
        assert client.answer(esc, "redis", None, "linear:u-1") is False
        assert client.cancel("pod-a", task_id, "linear:u-1") is True
        fake.set_task(task_id, status="done")
        assert client.cancel("pod-a", task_id, "linear:u-1") is False
        fake.fail_next("POST /tasks/pod-a", 503)
        with pytest.raises(DocketError, match="503"):
            client.create_task("pod-a", {"description": "d"})


def test_escalations_are_read_after_a_cursor() -> None:
    with FakeDocket() as fake:
        client = DocketClient(fake.url, fake.token)
        task_id, _ = client.create_task("pod-a", {"description": "d"})
        fake.ask(task_id)

        views, cursor = client.escalations("pod-a", task_id, 0)
        later, same = client.escalations("pod-a", task_id, cursor)

        assert [v["id"] for v in views] == ["esc-1"] and cursor == 1
        assert later == [] and same == 1
