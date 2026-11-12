"""SUBJECT: interfaces.http.startup -- the one line a service prints before it runs."""

from __future__ import annotations

from docket.interfaces.http import startup as _startup

SUBJECT = "docket.interfaces.http.startup"


def test_nothing_pending_and_nothing_due_is_no_line() -> None:
    assert _startup.will_run_line({}, {}) is None
    assert _startup.will_run_line({"app-dev": 0}, {"app-dev": 0}) is None


def test_pending_tasks_and_due_routines_are_named_per_pod_in_one_line() -> None:
    line = _startup.will_run_line({"app-dev": 3}, {"app-dev": 1})

    assert line == "will run 3 pending tasks in app-dev; 1 routine due in app-dev"


def test_the_counts_agree_with_their_noun_and_pods_without_work_are_left_out() -> None:
    line = _startup.will_run_line({"a": 1, "b": 2, "c": 0}, {"b": 2})

    assert line == "will run 1 pending task in a, 2 pending tasks in b; 2 routines due in b"
    assert "\n" not in line


def test_only_routines_due_is_still_a_line() -> None:
    assert _startup.will_run_line({}, {"web-research": 1}) == (
        "will run 1 routine due in web-research"
    )
