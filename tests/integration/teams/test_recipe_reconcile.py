"""The reconcile recipe's three queries, run through the real store over rows the test adds.

The recipe is a job whose model must not compute: a query finds the differences and a second one
checks them. Each case here adds rows the way the tools would (``RecordStore.add``, origin task
included) and reads what ``run_check`` returns for the query the shipped pipeline holds.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
import yaml
from tests.support.pods import build_pod, seed_empty_home

from docket.kernel import templates as _templates
from docket.kernel.ports import records
from docket.kernel.records_port import RecordOrigin
from docket.teams import pod
from docket.teams import records as _records
from docket.teams.builtin_roles import STARTER_ARCHETYPES

SUBJECT = "docket.teams.records"

RECIPE = _templates.RECIPES_DIR / "reconcile"
TASK = "task-1"


def _steps() -> dict[str, dict[str, Any]]:
    document = yaml.safe_load((RECIPE / "pipelines" / "reconcile.yaml").read_text("utf-8"))
    steps: dict[str, dict[str, Any]] = {}
    for step in document["steps"]:
        step_id = next(iter(step))
        steps[step_id] = step[step_id] if isinstance(step[step_id], dict) else step
    return steps


def _check(step_id: str) -> str:
    return str(_steps()[step_id]["check"]).strip()


@pytest.fixture(autouse=True)
def _books_pod(tmp_path: Path) -> Iterator[None]:
    with seed_empty_home(tmp_path):
        build_pod("books", pod.DEFAULT_POD_ROLES, codebase="/src/books")
        directory = Path(str(_records.pod_records_dir("books")))
        directory.mkdir(parents=True)
        for document in sorted((RECIPE / "records").glob("*.yaml")):
            (directory / document.name).write_text(document.read_text("utf-8"), encoding="utf-8")
            _records.ensure_set("books", _records.load_records_document(directory / document.name))
        yield


def _add(name: str, task: str, **values: Any) -> None:
    records.open("books").add(name, values, RecordOrigin(task, "s", name))


def _load(task: str, side_a: dict[str, str], side_b: dict[str, str]) -> None:
    """Each side as ``{ref: as_written}``; the amount is the integer the load step writes."""
    for name, rows in (("side_a", side_a), ("side_b", side_b)):
        for ref, written in rows.items():
            amount = int(written.replace(".", ""))
            _add(name, task, ref=ref, amount=amount, as_written=written, label=f"line {ref}")


def _find() -> list[tuple[Any, ...]]:
    return [tuple(r) for r in _records.run_check("books", _find_sql()).rows]


def _find_sql() -> str:
    text = str(_steps()["match"]["instructions"])
    return next(line for line in text.splitlines() if line.startswith("WITH cur AS"))


def _problems(step: str) -> list[tuple[Any, ...]]:
    return [tuple(r) for r in _records.run_check("books", _check(step), task=TASK).rows]


def _differences(task: str, *rows: tuple[str, str, int | None, int | None, str]) -> None:
    for ref, kind, amount_a, amount_b, explanation in rows:
        _add(
            "differences",
            task,
            ref=ref,
            kind=kind,
            amount_a=amount_a,
            amount_b=amount_b,
            explanation=explanation,
        )


A = {"1": "12.50", "2": "1.00", "3": "3.00", "4": "9.99"}
B = {"1": "1250", "2": "150", "9": "77", "4": "999"}


class TestTheDifferenceQuery:
    def test_it_finds_each_kind_and_not_the_pair_that_only_looks_different(self) -> None:
        _load(TASK, A, B)
        assert _find() == [
            ("2", "amount_differs", 100, 150),
            ("3", "only_a", 300, None),
            ("9", "only_b", None, 77),
        ]

    def test_a_difference_already_recorded_is_not_returned_again(self) -> None:
        _load(TASK, A, B)
        _differences(TASK, ("3", "only_a", 300, None, "no line in the second file"))
        assert [r[0] for r in _find()] == ["2", "9"]

    def test_the_next_task_compares_its_own_rows_with_the_same_refs(self) -> None:
        _load("task-0", {"1": "5.00"}, {"1": "700"})
        _differences("task-0", ("1", "amount_differs", 500, 700, "old"))
        _load(TASK, {"1": "5.00"}, {"1": "500"})
        assert _find() == []
        assert _problems("explained") == []

    def test_the_two_exports_equal_give_no_row(self) -> None:
        _load(TASK, {"1": "12.50", "2": "3.00"}, {"1": "1250", "2": "300"})
        assert _find() == []


class TestTheCompletenessQuery:
    def _full(self) -> None:
        _load(TASK, A, B)
        _differences(
            TASK,
            ("2", "amount_differs", 100, 150, "the second file says 150"),
            ("3", "only_a", 300, None, "absent from the second file"),
            ("9", "only_b", None, 77, "absent from the first file"),
        )

    def test_every_difference_present_and_explained_passes(self) -> None:
        self._full()
        assert _problems("explained") == []

    def test_a_difference_the_step_left_out_is_named(self) -> None:
        _load(TASK, A, B)
        _differences(
            TASK,
            ("2", "amount_differs", 100, 150, "the second file says 150"),
            ("3", "only_a", 300, None, "absent from the second file"),
        )
        assert _problems("explained") == [("9", "missing from differences")]

    def test_a_difference_the_query_does_not_find_is_named(self) -> None:
        self._full()
        _differences(TASK, ("1", "amount_differs", 1250, 1250, "they look different"))
        assert _problems("explained") == [("1", "not a difference the query finds")]

    def test_a_kind_or_an_amount_copied_wrongly_is_named(self) -> None:
        _load(TASK, A, B)
        _differences(
            TASK,
            ("2", "amount_differs", 100, 105, "typo"),
            ("3", "only_b", 300, None, "wrong kind"),
            ("9", "only_b", None, 77, "fine"),
        )
        assert _problems("explained") == [
            ("2", "kind or amounts differ from the query"),
            ("3", "kind or amounts differ from the query"),
        ]

    def test_an_unexplained_difference_is_named(self) -> None:
        _load(TASK, A, B)
        _differences(
            TASK,
            ("2", "amount_differs", 100, 150, "   "),
            ("3", "only_a", 300, None, "absent"),
            ("9", "only_b", None, 77, "absent"),
        )
        assert _problems("explained") == [("2", "no explanation")]

    def test_rows_of_another_task_are_not_read(self) -> None:
        _load("task-0", A, B)
        _differences("task-0", ("2", "amount_differs", 100, 150, "old"))
        _load(TASK, {"1": "1.00"}, {"1": "100"})
        assert _problems("explained") == []


class TestTheLoadQuery:
    def test_a_load_that_follows_its_text_passes(self) -> None:
        _load(TASK, A, B)
        assert _problems("loaded") == []

    def test_an_amount_that_does_not_follow_its_text_is_named(self) -> None:
        _load(TASK, {"1": "12.50"}, {"1": "1250"})
        _add("side_a", TASK, ref="2", amount=12, as_written="12.50", label="x")
        assert _problems("loaded") == [("side_a", "2", "amount does not follow as_written")]

    def test_a_set_with_no_row_from_this_task_is_named(self) -> None:
        _load(TASK, {"1": "12.50"}, {})
        assert _problems("loaded") == [("side_b", "", "no row from this task")]

    def test_a_task_that_loaded_nothing_fails_whatever_an_earlier_task_loaded(self) -> None:
        _load("task-0", {"1": "12.50"}, {"1": "12.50"})
        assert set(_problems("loaded")) == {
            ("side_a", "", "no row from this task"),
            ("side_b", "", "no row from this task"),
        }


class TestTheRecipeTextAgrees:
    def test_the_readme_holds_each_query_the_pipeline_runs_verbatim(self) -> None:
        readme = (RECIPE / "README.md").read_text(encoding="utf-8")
        blocks = set(re.findall(r"```sql\n(.*?)\n```", readme, flags=re.S))
        steps = _steps()
        report = str(steps["report"]["instructions"]).splitlines()
        expected = {
            _check("loaded"),
            _check("explained"),
            _find_sql(),
            *(line for line in report if line.startswith("WITH cur AS")),
        }
        assert len(expected) == 5
        assert expected <= blocks

    def test_the_eval_task_runs_the_shipped_pipeline_unchanged(self) -> None:
        task = Path(__file__).parents[3] / "evals/tasks/capability/reconcile-two-exports"
        shipped = (RECIPE / "pipelines" / "reconcile.yaml").read_text(encoding="utf-8")
        assert (task / "pipeline.yaml").read_text(encoding="utf-8") == shipped

    def test_no_step_can_run_a_command_or_name_a_model(self) -> None:
        text = (RECIPE / "pipelines" / "reconcile.yaml").read_text(encoding="utf-8")
        steps = yaml.safe_load(text)["steps"]
        assert all("run" not in s and "model" not in s for s in steps)

    def test_the_analyst_and_the_writer_hold_no_shell(self) -> None:
        for name in ("analyst", "writer"):
            assert "bash" in STARTER_ARCHETYPES[name].denied_tools


def test_the_report_step_is_offered_the_export_and_nothing_else() -> None:
    assert _steps()["report"]["tools"] == ["rec__export"]
