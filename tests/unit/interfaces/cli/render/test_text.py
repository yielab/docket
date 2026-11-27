"""How docket words a count, a token figure, a duration, a time, a path and an unset value."""

from __future__ import annotations

import time
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path

import pytest

from docket.interfaces.cli.render import text

SUBJECT = "docket.interfaces.cli.render.text"

_UUID = "0a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d"


@pytest.mark.parametrize(
    ("n", "noun", "plural", "expected"),
    [
        (1, "task", None, "1 task"),
        (2, "task", None, "2 tasks"),
        (0, "task", None, "0 tasks"),
        (2, "policy", "policies", "2 policies"),
        (1, "policy", "policies", "1 policy"),
    ],
)
def test_count_agrees_the_noun_with_the_number(
    n: int, noun: str, plural: str | None, expected: str
) -> None:
    assert text.count(n, noun, plural) == expected


@pytest.mark.parametrize(
    ("n", "expected"),
    [
        (0, "0"),
        (316, "316"),
        (999, "999"),
        (1000, "1k"),
        (9200, "9.2k"),
        (12000, "12k"),
        (999_949, "999.9k"),
        (999_950, "1M"),
        (1_234_567, "1.2M"),
        (12_000_000, "12M"),
    ],
)
def test_tokens_use_a_lowercase_k_and_one_decimal_without_a_trailing_zero(
    n: int, expected: str
) -> None:
    assert text.tokens(n) == expected


@pytest.mark.parametrize(
    ("seconds", "expected"),
    [
        (0, "0s"),
        (0.4, "0.4s"),
        (0.96, "1s"),
        (9, "9s"),
        (9.4, "9s"),
        (59.6, "1m 00s"),
        (92, "1m 32s"),
        (125, "2m 05s"),
        (3600, "1h 00m"),
        (7500, "2h 05m"),
        (-3, "0s"),
    ],
)
def test_duration_picks_the_unit_that_reads_best(seconds: float, expected: str) -> None:
    assert text.duration(seconds) == expected


@pytest.fixture
def utc() -> Iterator[None]:
    """Run the test with the local zone fixed at UTC."""
    import os

    before = os.environ.get("TZ")
    os.environ["TZ"] = "UTC"
    time.tzset()
    yield
    if before is None:
        del os.environ["TZ"]
    else:
        os.environ["TZ"] = before
    time.tzset()


@pytest.mark.parametrize(
    ("iso", "expected"),
    [
        ("2026-11-26T19:34:25", "19:34:25"),
        ("2026-11-26T19:34:25+00:00", "19:34:25"),
        ("2026-11-26T19:34:25Z", "19:34:25"),
        ("2026-11-25T19:34:25+00:00", "Nov 25 19:34"),
        ("2026-12-01T08:05:00+00:00", "Dec 1 08:05"),
        ("2026-11-26T19:34:25+02:00", "17:34:25"),
        ("not a time", "not a time"),
        ("", ""),
    ],
)
def test_clock_is_local_time_short_on_the_same_day(utc: None, iso: str, expected: str) -> None:
    assert text.clock(iso, now=datetime(2026, 11, 26, 23, 0, 0)) == expected


@pytest.mark.parametrize(
    ("given", "expected"),
    [
        ("/work/app", "."),
        ("/work/app/src/x.py", "./src/x.py"),
        ("/home/me", "~"),
        ("/home/me/notes/a.md", "~/notes/a.md"),
        ("/etc/hosts", "/etc/hosts"),
        ("/work/application", "/work/application"),
        ("relative/p", "relative/p"),
    ],
)
def test_path_is_relative_to_the_cwd_then_the_home(given: str, expected: str) -> None:
    assert text.path(given, cwd=Path("/work/app"), home=Path("/home/me")) == expected


def test_path_prefers_the_cwd_when_it_sits_under_the_home() -> None:
    assert text.path("/home/me/app/x", cwd=Path("/home/me/app"), home=Path("/home/me")) == "./x"


@pytest.mark.parametrize(
    ("ref", "expected"),
    [
        (f"task-{_UUID}", f"task-{_UUID}"[:18]),
        (f"run-{_UUID}", f"run-{_UUID}"[:17]),
        ("task-0a1b2c3d4e5f", "task-0a1b2c3d4e5f"),
        ("lead", "lead"),
        ("", ""),
        ("app-dev", "app-dev"),
    ],
)
def test_short_cuts_only_a_kind_and_uuid_reference(ref: str, expected: str) -> None:
    assert text.short(ref) == expected


def test_short_of_a_task_matches_the_form_task_list_prints() -> None:
    from docket.tasks.domain.refs import short_id

    assert text.short(f"task-{_UUID}") == short_id(f"task-{_UUID}")


@pytest.mark.parametrize(
    ("given", "expected"),
    [
        (None, ""),
        ("", ""),
        ([], ""),
        ((), ""),
        (True, "true"),
        (False, "false"),
        (0, "0"),
        ("x", "x"),
        (["a", "b"], "a, b"),
        (("a", 2), "a, 2"),
    ],
)
def test_value_leaves_an_unset_one_empty_for_fields_to_mark(given: object, expected: str) -> None:
    assert text.value(given) == expected
