"""The syntactic filter of a records-check query and the report a failed check carries. See
specs/functional/pipeline-format.spec.md ("Records-check steps") and pod-records.spec.md
("Pipeline checks")."""

from __future__ import annotations

import pytest

from docket.kernel.records_port import Rows
from docket.pipeline.domain.records_check import check_problem, check_report

SUBJECT = "docket.pipeline.domain.records_check"


class TestCheckProblem:
    @pytest.mark.parametrize(
        "sql",
        [
            "SELECT ref FROM entries WHERE amount IS NULL",
            "  select ref from entries  ",
            "SELECT ref FROM entries;",
            "SELECT ref FROM entries ;  \n",
            "WITH d AS (SELECT ref FROM entries) SELECT ref FROM d",
            "-- a note\nSELECT ref FROM entries",
            "/* a note */ SELECT ref FROM entries",
            "SELECT ';' AS semi FROM entries",
            "SELECT ref FROM entries WHERE note = 'it''s; fine'",
            'SELECT "a;b" FROM entries',
            "SELECT ref FROM entries WHERE _task = :task",
            "SELECT ref FROM entries WHERE _task = :task AND ref <> ':pod' AND ref <> '?'",
            "SELECT a$b FROM entries -- :pod ? @x",
        ],
    )
    def test_one_select_is_accepted(self, sql: str) -> None:
        assert check_problem(sql) is None

    @pytest.mark.parametrize(
        ("sql", "reason"),
        [
            ("", "empty"),
            ("   \n", "empty"),
            ("UPDATE entries SET amount = 1", "SELECT"),
            ("DELETE FROM entries", "SELECT"),
            ("PRAGMA table_info(entries)", "SELECT"),
            ("ATTACH DATABASE 'x' AS x", "SELECT"),
            ("INSERT INTO entries VALUES (1)", "SELECT"),
            ("SELECT 1; SELECT 2", "one statement"),
            ("SELECT 1; DROP TABLE entries", "one statement"),
            ("SELECT 1;; ", "one statement"),
            ("SELECT 'unterminated", "quote"),
        ],
    )
    def test_anything_else_is_refused_with_its_reason(self, sql: str, reason: str) -> None:
        problem = check_problem(sql)
        assert problem is not None
        assert reason in problem

    @pytest.mark.parametrize(
        ("sql", "named"),
        [
            ("SELECT ref FROM entries WHERE _task = :pod", ":pod"),
            ("SELECT ref FROM entries WHERE _task = :Task", ":Task"),
            ("SELECT ref FROM entries WHERE _task = @task", "@task"),
            ("SELECT ref FROM entries WHERE _task = $task", "$task"),
            ("SELECT ref FROM entries WHERE _task = :task AND ref = :foo", ":foo"),
        ],
    )
    def test_a_parameter_other_than_task_is_refused_by_name(self, sql: str, named: str) -> None:
        problem = check_problem(sql)
        assert problem is not None
        assert named in problem
        assert ":task" in problem

    @pytest.mark.parametrize("sql", ["SELECT ref FROM entries WHERE _task = ?", "SELECT ?2"])
    def test_a_positional_placeholder_is_refused(self, sql: str) -> None:
        problem = check_problem(sql)
        assert problem is not None
        assert "positional" in problem and ":task" in problem


class TestCheckReport:
    def test_the_message_the_columns_and_each_row(self) -> None:
        rows = Rows(columns=("ref", "amount"), rows=[("a1", None), ("b2", None)], cut=0)
        assert check_report("entries with no amount", rows) == (
            "entries with no amount\nref=a1 amount=None\nref=b2 amount=None"
        )

    def test_a_cut_count_is_named(self) -> None:
        rows = Rows(columns=("ref",), rows=[("a1",)], cut=7)
        assert check_report("", rows).endswith("(+7 more)")

    def test_no_message_says_what_happened(self) -> None:
        rows = Rows(columns=("ref",), rows=[("a1",)], cut=0)
        assert check_report("", rows).startswith("the check returned rows")
