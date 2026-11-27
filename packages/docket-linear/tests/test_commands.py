"""Which comments are commands, and whose commands are acted on."""

from __future__ import annotations

import pytest
from docket_linear.commands import Answer, Start, Stop, command_of, parse
from docket_linear.domain import Comment

LISTED = frozenset({"u-1"})


def comment(body: str, user: str | None = "u-1") -> Comment:
    return Comment(id="c-1", body=body, created_at="2026-11-26T10:00:00.000Z", user_id=user)


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        ("/start", Start()),
        ("  /stop \n", Stop()),
        ("/answer 1", Answer(1, "")),
        ("/answer 2 use the smaller one", Answer(2, "use the smaller one")),
        ("/answer 3 line one\nline two", Answer(3, "line one\nline two")),
    ],
)
def test_a_whole_comment_that_is_one_command_parses(body: str, expected: object) -> None:
    assert parse(body) == expected


@pytest.mark.parametrize(
    "body",
    [
        "please /start this",
        "/start now",
        "/answer",
        "/answer one",
        "/answer -1",
        "/answer 1.5 x",
        "/STOP",
        "/stop\n/start",
        "",
        "> /stop",
    ],
)
def test_anything_else_is_not_a_command(body: str) -> None:
    assert parse(body) is None


def test_a_command_counts_only_from_a_listed_user() -> None:
    assert command_of(comment("/stop"), LISTED) == Stop()
    assert command_of(comment("/stop", user="u-2"), LISTED) is None
    assert command_of(comment("/stop", user=None), LISTED) is None
