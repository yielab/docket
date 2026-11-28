"""The ``review`` recipe's two queries, run as the product runs them: the coverage check of the
``covered`` step and the sample a person reads, over the recipe's own record sets in the real
store."""

from __future__ import annotations

import re
from collections.abc import Iterator
from pathlib import Path

import pytest
import yaml
from tests.support.pods import build_pod, seed_empty_home

from docket.kernel import clock as _clock
from docket.kernel.ports import records
from docket.kernel.records_port import RecordOrigin
from docket.kernel.templates import RECIPES_DIR
from docket.teams import pod
from docket.teams import records as _records

SUBJECT = "docket.teams.records"

_RECIPE = RECIPES_DIR / "review"
_STEPS = {
    next(iter(step)): step
    for step in yaml.safe_load((_RECIPE / "pipeline.yaml").read_text(encoding="utf-8"))["steps"]
}
_COVERED = _STEPS["covered"]["covered"]["check"]
_SAMPLE_MESSAGE = _STEPS["sample"]["sample"]["input"]["message"]
_SAMPLE = re.search(r'--sql "([^"]+)"', _SAMPLE_MESSAGE)
_VERDICTS = ("meets", "fails", "unclear")


@pytest.fixture(autouse=True)
def _review_pod(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    ticks = iter(range(10_000))
    monkeypatch.setattr(_clock, "stamp", lambda: f"2026-11-28T10:00:00.{next(ticks):05d}Z")
    with seed_empty_home(tmp_path):
        build_pod("shop", pod.DEFAULT_POD_ROLES, codebase="/src/shop")
        directory = Path(str(_records.pod_records_dir("shop")))
        directory.mkdir(parents=True)
        for path in sorted((_RECIPE / "records").glob("*.yaml")):
            (directory / path.name).write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
            _records.ensure_set("shop", _records.load_records_document(directory / path.name))
        yield


def _add(task: str, record_set: str, **values: object) -> None:
    records.open("shop").add(record_set, values, RecordOrigin(task, "s", "judge"))


def _cell(
    task: str, item: str, criterion: str, verdict: str = "meets", quote: str = "a quote"
) -> None:
    _add(
        task,
        "findings",
        cell=f"{item}/{criterion}",
        item=item,
        criterion=criterion,
        verdict=verdict,
        reason="because",
        quote=quote,
    )


def _task(
    task: str, items: tuple[str, ...] = ("a", "b"), criteria: tuple[str, ...] = ("C1", "C2")
) -> None:
    for criterion in criteria:
        _add(task, "criteria", criterion=criterion, text=f"criterion {criterion}")
    for item in items:
        _add(task, "items", item=item, source=f"{item}.txt")


def _problems(task: str) -> list[tuple[str, ...]]:
    found = _records.run_check("shop", _COVERED, task=task)
    return [tuple(str(v) for v in row) for row in found.rows]


class TestCovered:
    def test_every_item_with_a_row_for_every_criterion_returns_no_row(self) -> None:
        _task("t1")
        for item in ("a", "b"):
            for criterion in ("C1", "C2"):
                _cell("t1", item, criterion)
        assert _problems("t1") == []

    def test_an_item_with_a_criterion_missing_names_the_cell(self) -> None:
        _task("t1")
        for cell in (("a", "C1"), ("a", "C2"), ("b", "C1")):
            _cell("t1", *cell)
        assert _problems("t1") == [("no finding for this cell", "b", "C2")]

    def test_an_item_with_no_row_at_all_is_missing_every_criterion(self) -> None:
        _task("t1")
        _cell("t1", "a", "C1")
        _cell("t1", "a", "C2")
        assert _problems("t1") == [
            ("no finding for this cell", "b", "C1"),
            ("no finding for this cell", "b", "C2"),
        ]

    def test_a_verdict_outside_the_three_is_named(self) -> None:
        _task("t1", items=("a",), criteria=("C1",))
        _cell("t1", "a", "C1", verdict="Pass")
        assert _problems("t1") == [("verdict is not meets, fails or unclear", "a", "C1")]

    @pytest.mark.parametrize("verdict", ["meets", "fails"])
    def test_a_verdict_with_no_quote_is_named(self, verdict: str) -> None:
        _task("t1", items=("a",), criteria=("C1",))
        _cell("t1", "a", "C1", verdict=verdict, quote="  ")
        assert _problems("t1") == [(f"no quote for a {verdict}", "a", "C1")]

    def test_unclear_needs_no_quote(self) -> None:
        _task("t1", items=("a",), criteria=("C1",))
        _add(
            "t1",
            "findings",
            cell="a/C1",
            item="a",
            criterion="C1",
            verdict="unclear",
            reason="silent",
        )
        assert _problems("t1") == []

    def test_a_task_that_loaded_nothing_returns_a_row_for_each_gap(self) -> None:
        _add("t1", "criteria", criterion="C1", text="criterion")
        assert _problems("t1") == [("no item was recorded", "", "")]

    def test_a_task_that_wrote_no_row_fails_whatever_an_earlier_task_wrote(self) -> None:
        _task("t1")
        for item in ("a", "b"):
            for criterion in ("C1", "C2"):
                _cell("t1", item, criterion)
        assert _problems("t1") == []
        assert _problems("t2") == [
            ("no criterion was loaded", "", ""),
            ("no item was recorded", "", ""),
        ]

    def test_the_rows_of_an_earlier_task_do_not_count_against_the_next(self) -> None:
        _task("t1")
        _cell("t1", "a", "C1")
        _task("t2", items=("a",), criteria=("C1",))
        _cell("t2", "a", "C1")
        assert _problems("t2") == []

    def test_an_item_of_the_same_name_in_a_later_task_needs_its_own_row(self) -> None:
        _task("t1", items=("a",), criteria=("C1",))
        _cell("t1", "a", "C1")
        _task("t2", items=("a",), criteria=("C1",))
        assert _problems("t2") == [("no finding for this cell", "a", "C1")]


class TestSample:
    def test_the_message_holds_one_query_and_it_is_a_select(self) -> None:
        assert _SAMPLE is not None
        assert _SAMPLE.group(1).startswith("SELECT ")

    def test_every_fails_and_unclear_row_and_every_fifth_meets_row_are_picked(self) -> None:
        assert _SAMPLE is not None
        _task("t0", items=("old",), criteria=("C1",))
        _cell("t0", "old", "C1", verdict="fails")
        items = tuple(f"i{n}" for n in range(6))
        _task("t1", items=items, criteria=("C1",))
        for n, item in enumerate(items):
            verdict = {2: "fails", 4: "unclear"}.get(n, "meets")
            _cell("t1", item, "C1", verdict=verdict)
        found = _records.run_check("shop", _SAMPLE.group(1))
        # The six rows of t1 take _id 2 to 7 (t0 holds 1): 4 fails, 6 unclear, and 5 is the
        # one meets row whose _id is a multiple of five.
        assert [row[0] for row in found.rows] == ["i2/C1", "i3/C1", "i4/C1"]
        assert _records.run_check("shop", _SAMPLE.group(1)).rows == found.rows


def test_the_report_step_is_offered_no_tool_that_adds_a_row() -> None:
    # Seen in the recipe's first hosted eval: with every records tool in reach, the Writer judged
    # the items again in the report step and added a second set of rows under other names.
    document = yaml.safe_load((_RECIPE / "pipeline.yaml").read_text(encoding="utf-8"))
    report = next(step for step in document["steps"] if "report" in step)
    assert report["tools"] == ["rec__export", "read", "write"]
