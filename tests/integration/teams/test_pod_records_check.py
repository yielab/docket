"""A pipeline's ``check`` step against a pod's records: what ``pod update`` refuses, and what
``run_check`` reads through the real store."""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path

import pytest
from tests.support.pods import build_pod, seed_empty_home

from docket.kernel.ports import records
from docket.kernel.records import RecordsError
from docket.kernel.records_port import RecordOrigin
from docket.teams import pod
from docket.teams import records as _records
from docket.teams.apply import model as _model
from docket.teams.apply import plan as _pod_apply

SUBJECT = "docket.teams.records"

_ENTRIES = """\
kind: records
name: entries
description: Rows read off the invoices.
key: ref
columns:
  - {name: ref, type: string, required: true}
  - {name: amount, type: number}
"""
_QUERY = "SELECT ref FROM entries WHERE amount IS NULL"


@pytest.fixture(autouse=True)
def _shop_pod(tmp_path: Path) -> Iterator[None]:
    with seed_empty_home(tmp_path):
        build_pod("shop", pod.DEFAULT_POD_ROLES, codebase="/src/shop")
        yield


def _directory(tmp_path: Path, check: str, *, sets: bool = True) -> Path:
    directory = tmp_path / "recipe"
    directory.mkdir()
    (directory / "pod.yaml").write_text("kind: pod\nname: r\n", encoding="utf-8")
    quoted = json.dumps(check)
    (directory / "pipeline.yaml").write_text(
        "name: checked\nsteps:\n  - lead: lead\n"
        f"  - complete: {{check: {quoted}, message: entries with no amount}}\n"
        "  - build: implementer\n",
        encoding="utf-8",
    )
    if sets:
        (directory / "records").mkdir()
        (directory / "records" / "entries.yaml").write_text(_ENTRIES, encoding="utf-8")
    return directory


class TestPodUpdateRefuses:
    def test_a_check_over_a_declared_set_plans(self, tmp_path: Path) -> None:
        plan = _pod_apply.plan_apply("shop", _directory(tmp_path, _QUERY))
        assert any(i.kind == "pipeline" for i in plan.items)

    @pytest.mark.parametrize(
        ("check", "reason"),
        [
            ("UPDATE entries SET amount = 1", "must be one SELECT"),
            ("SELECT ref FROM entries; SELECT 1", "one statement"),
            ("PRAGMA table_info(entries)", "must be one SELECT"),
            ("ATTACH DATABASE 'x' AS x", "must be one SELECT"),
            ("SELECT ref FROM entries WHERE _task = :other", "the parameter :other"),
            ("SELECT ref FROM entries WHERE _task = ?", "positional"),
        ],
    )
    def test_a_query_that_is_not_one_select_names_the_step_and_why(
        self, tmp_path: Path, check: str, reason: str
    ) -> None:
        with pytest.raises(_model.PodApplyError) as raised:
            _pod_apply.plan_apply("shop", _directory(tmp_path, check))
        assert "step 'complete'" in str(raised.value)
        assert reason in str(raised.value)

    def test_a_check_that_names_the_running_task_plans(self, tmp_path: Path) -> None:
        query = "SELECT ref FROM entries WHERE _task = :task AND amount IS NULL"
        plan = _pod_apply.plan_apply("shop", _directory(tmp_path, query))
        assert any(i.kind == "pipeline" for i in plan.items)

    def test_a_pod_with_no_record_set_names_the_step(self, tmp_path: Path) -> None:
        with pytest.raises(_model.PodApplyError) as raised:
            _pod_apply.plan_apply("shop", _directory(tmp_path, _QUERY, sets=False))
        assert "step 'complete'" in str(raised.value)
        assert "declares no record set" in str(raised.value)


def _fill(amounts: list[float | None], task: str = "t") -> None:
    directory = Path(str(_records.pod_records_dir("shop")))
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "entries.yaml").write_text(_ENTRIES, encoding="utf-8")
    _records.ensure_set("shop", _records.load_records_document(directory / "entries.yaml"))
    for n, amount in enumerate(amounts):
        values = {"ref": f"{task}-r{n}"} | ({"amount": amount} if amount is not None else {})
        records.open("shop").add("entries", values, RecordOrigin(task, "s", "capture"))


class TestRunCheck:
    def test_no_row_is_an_empty_result(self) -> None:
        _fill([1.0, 2.0])
        result = _records.run_check("shop", _QUERY)
        assert result.rows == [] and result.cut == 0

    def test_the_first_rows_are_kept_and_the_rest_counted(self) -> None:
        _fill([None] * 9)
        result = _records.run_check("shop", _QUERY)
        assert [r[0] for r in result.rows] == ["t-r0", "t-r1", "t-r2", "t-r3", "t-r4"]
        assert result.cut == 4

    def test_an_unknown_table_is_the_stores_refusal(self) -> None:
        _fill([1.0])
        with pytest.raises(RecordsError, match="no such table"):
            _records.run_check("shop", "SELECT ref FROM nowhere")

    def test_a_write_is_refused_by_the_connection(self) -> None:
        _fill([1.0])
        with pytest.raises(RecordsError, match="refused"):
            _records.run_check("shop", "UPDATE entries SET amount = 9")

    def test_a_query_past_the_time_bound_is_stopped(self) -> None:
        _fill([1.0])
        forever = "WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i + 1 FROM n) SELECT i FROM n"
        with pytest.raises(RecordsError, match="stopped after"):
            _records.run_check("shop", forever, timeout_s=0.2)


class TestRunCheckNamesTheTask:
    _NAMED = "SELECT ref FROM entries WHERE _task = :task AND amount IS NULL"

    def _two_tasks(self) -> None:
        _fill([None, 1.0], task="a")
        _fill([2.0], task="b")

    def test_only_the_rows_of_the_running_task_are_seen(self) -> None:
        self._two_tasks()
        assert [r[0] for r in _records.run_check("shop", self._NAMED, task="a").rows] == ["a-r0"]
        assert _records.run_check("shop", self._NAMED, task="b").rows == []

    def test_a_task_that_wrote_no_row_sees_none(self) -> None:
        self._two_tasks()
        found = _records.run_check("shop", "SELECT ref FROM entries WHERE _task = :task", task="c")
        assert found.rows == []

    def test_a_query_that_does_not_name_it_reads_every_task(self) -> None:
        self._two_tasks()
        found = _records.run_check("shop", _QUERY, task="b")
        assert [r[0] for r in found.rows] == ["a-r0"]
