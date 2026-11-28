"""The `extract` recipe: documents in a folder become rows that two queries judge with no model.

The whole product runs for real as ``python -m docket`` subprocesses; only the model is faked. The pod
is a ``routine`` one on a working directory with the recipe applied by name. Only the e2e harness
drives a routine pod with record sets, so the three outcomes of the card live here.
"""

from __future__ import annotations

import csv
from collections.abc import Callable
from pathlib import Path
from typing import Any

from tests.support import e2e_oracles as oracles
from tests.support.e2e import World
from tests.support.e2e_workdir import workdir_pod
from tests.support.model_server import FakeModel, Reply, call, say

TASK = "Extract the items and the stated totals of the documents in this folder"


def _documents(work_dir: Path) -> None:
    (work_dir / "a.txt").write_text("Bolt 1000\nNut 1500\nTotal 2500\n", encoding="utf-8")
    (work_dir / "b.txt").write_text("Washer 300\nTotal 300\n", encoding="utf-8")


def _rows(*items: tuple[str, str, int | None], totals: dict[str, int]) -> list[Reply]:
    """The Analyst's adds: one document row per total, one item row per ``(source, label, amount)``."""
    replies = [
        call("rec__documents__add", f"d{n}", source=source, stated_total=total)
        for n, (source, total) in enumerate(totals.items())
    ]
    seen: dict[str, int] = {}
    for n, (source, label, amount) in enumerate(items):
        seen[source] = seen.get(source, 0) + 1
        values: dict[str, Any] = {
            "ref": f"{source}:{seen[source]}",
            "source": source,
            "label": label,
        } | ({"amount": amount} if amount is not None else {})
        replies.append(call("rec__items__add", f"i{n}", **values))
    return replies


def _report() -> list[Reply]:
    return [
        call(
            "rec__export",
            "x1",
            sql="SELECT source, page, ref, label, amount FROM items ORDER BY source, _id",
            path="items.csv",
        ),
        call(
            "rec__export",
            "x2",
            sql=(
                "SELECT d.source, d.stated_total, SUM(i.amount) AS items_sum FROM documents d "
                "LEFT JOIN items i ON i.source = d.source GROUP BY d.source, d.stated_total "
                "ORDER BY d.source"
            ),
            path="totals.csv",
        ),
        say("items.csv and totals.csv are written."),
    ]


def _drain(w: World) -> None:
    """Run the pod's queue; a task that fails exits 1, which a test asserts on the task itself."""
    w.docket("run", "--pod", w.pod, "--timeout", "45", check=False)


def _steps(w: World, task_id: str) -> list[tuple[str, str]]:
    return [
        (e, s)
        for (e, _r, s) in oracles.trace_skeleton(w, w.pod, task_id)
        if e in ("hop_started", "command_step", "route_taken")
    ]


def test_rows_that_are_whole_and_tie_reach_the_report_and_the_task_ends_done(
    world: Callable[..., World], fake_model: Callable[..., FakeModel]
) -> None:
    rows = _rows(
        ("a.txt", "Bolt", 1000),
        ("a.txt", "Nut", 1500),
        ("b.txt", "Washer", 300),
        totals={"a.txt": 2500, "b.txt": 300},
    )
    model = fake_model(
        script={"analyst": [*rows, say("2 documents, 3 items")], "writer": _report()},
    )
    w, work_dir = workdir_pod(world, model)
    _documents(work_dir)
    w.docket("pod", "update", "extract", "--pod", w.pod)
    task_id = w.add_task(TASK)

    _drain(w)

    assert w.stored_task(task_id)["status"] == "done"
    assert _steps(w, task_id) == [
        ("hop_started", "capture"),
        ("command_step", "complete"),
        ("command_step", "tie"),
        ("hop_started", "report"),
    ]
    with (work_dir / "items.csv").open(encoding="utf-8", newline="") as f:
        exported = list(csv.DictReader(f))
    assert [(r["ref"], r["amount"]) for r in exported] == [
        ("a.txt:1", "1000"),
        ("a.txt:2", "1500"),
        ("b.txt:1", "300"),
    ]
    with (work_dir / "totals.csv").open(encoding="utf-8", newline="") as f:
        assert [(r["source"], r["stated_total"], r["items_sum"]) for r in csv.DictReader(f)] == [
            ("a.txt", "2500", "2500"),
            ("b.txt", "300", "300"),
        ]
    capture_tools = model.by_role("analyst")[0].tools
    assert "rec__items__add" in capture_tools and "bash" not in capture_tools
    assert "rec__export" in model.by_role("writer")[0].tools
    oracles.assert_log_verifies(w)


def test_an_item_without_its_amount_is_sent_back_once_with_the_message_and_then_fails(
    world: Callable[..., World], fake_model: Callable[..., FakeModel]
) -> None:
    rows = _rows(
        ("a.txt", "Bolt", 1000),
        ("a.txt", "Nut", None),
        ("b.txt", "Washer", 300),
        totals={"a.txt": 2500, "b.txt": 300},
    )
    model = fake_model(script={"analyst": [*rows, say("recorded"), say("recorded again")]})
    w, work_dir = workdir_pod(world, model)
    _documents(work_dir)
    w.docket("pod", "update", "extract", "--pod", w.pod)
    task_id = w.add_task(TASK)

    _drain(w)

    stored = w.stored_task(task_id)
    assert stored["status"] == "failed"
    assert "routing budget" in stored["reason"] and "complete" in stored["reason"]
    assert _steps(w, task_id) == [
        ("hop_started", "capture"),
        ("command_step", "complete"),
        ("route_taken", "fail>capture"),
        ("hop_started", "capture"),
        ("command_step", "complete"),
        ("route_taken", "fail>capture"),
    ]
    sent_back = next(
        r for r in model.by_role("analyst") if "GATE FAILED: complete" in r.last_user_text
    )
    assert "The rows are not whole" in sent_back.last_user_text
    assert "problem=item has no amount" in sent_back.last_user_text
    assert "ref=a.txt:2" in sent_back.last_user_text
    assert not model.by_role("writer")


def test_totals_that_do_not_tie_fail_at_the_tie_step_and_name_the_document(
    world: Callable[..., World], fake_model: Callable[..., FakeModel]
) -> None:
    rows = _rows(
        ("a.txt", "Bolt", 1000),
        ("a.txt", "Nut", 1000),
        ("b.txt", "Washer", 300),
        totals={"a.txt": 2500, "b.txt": 300},
    )
    model = fake_model(script={"analyst": [*rows, say("recorded"), say("recorded again")]})
    w, work_dir = workdir_pod(world, model)
    _documents(work_dir)
    w.docket("pod", "update", "extract", "--pod", w.pod)
    task_id = w.add_task(TASK)

    _drain(w)

    stored = w.stored_task(task_id)
    assert stored["status"] == "failed"
    assert "routing budget" in stored["reason"] and "tie" in stored["reason"]
    assert [s for (e, s) in _steps(w, task_id) if e == "command_step"] == [
        "complete",
        "tie",
        "complete",
        "tie",
    ]
    sent_back = next(r for r in model.by_role("analyst") if "GATE FAILED: tie" in r.last_user_text)
    assert "source=a.txt" in sent_back.last_user_text
    assert "stated_total=2500" in sent_back.last_user_text
    assert "items_sum=2000" in sent_back.last_user_text
    assert "source=b.txt" not in sent_back.last_user_text
    assert not model.by_role("writer")
