"""The two queries of the `extract` recipe, run against its own record sets on the real store.

The recipe's pipeline is read as shipped (`templates/recipes/extract/`), so a query that stops
catching a defect fails here. The e2e file `tests/e2e/test_recipe_extract.py` drives the three
outcomes through a pod; this file pins what each query catches and what it lets through.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml

import docket.kernel.templates as _templates
from docket.kernel.records_port import ReadLimits, RecordOrigin, RecordStore
from docket.platform.records_sqlite import SqliteRecordStore
from docket.teams.records import load_records_document, records_files

SUBJECT = "docket.platform.records_sqlite"

RECIPE = _templates.RECIPES_DIR / "extract"
ORIGIN = RecordOrigin(task="t-1", session="s-1", step="capture")
ALL = ReadLimits(max_rows=50, max_chars=20000)


def _check(step_id: str) -> str:
    spec = yaml.safe_load((RECIPE / "pipeline.yaml").read_text(encoding="utf-8"))
    (step,) = [s[step_id] for s in spec["steps"] if step_id in s]
    return str(step["check"])


def _store(tmp_path: Path) -> RecordStore:
    store = SqliteRecordStore(tmp_path / "records.sqlite")
    for path in records_files(RECIPE):
        store.declare(load_records_document(path))
    return store


def _add(store: RecordStore, items: list[dict[str, Any]], documents: list[dict[str, Any]]) -> None:
    for values in documents:
        store.add("documents", values, ORIGIN)
    for values in items:
        store.add("items", values, ORIGIN)


def _item(source: str, n: int, amount: int | None, **more: Any) -> dict[str, Any]:
    return {"ref": f"{source}:{n}", "source": source, "label": f"line {n}", "amount": amount} | more


def _problems(store: RecordStore, step_id: str) -> list[tuple[Any, ...]]:
    return [tuple(r) for r in store.read(_check(step_id), ALL).rows]


@pytest.fixture
def store(tmp_path: Path) -> RecordStore:
    return _store(tmp_path)


def test_the_sets_the_recipe_ships_declare_the_columns_both_checks_read() -> None:
    sets = {s.name: s for s in map(load_records_document, records_files(RECIPE))}
    assert set(sets) == {"items", "documents"}
    assert sets["items"].key == "ref" and sets["documents"].key == "source"
    assert {c.name: c.type for c in sets["items"].columns} == {
        "ref": "string",
        "source": "string",
        "page": "integer",
        "label": "string",
        "amount": "integer",
    }
    assert {c.name: c.type for c in sets["documents"].columns} == {
        "source": "string",
        "stated_total": "integer",
    }


def test_rows_that_are_whole_and_tie_return_no_row_from_either_query(store: RecordStore) -> None:
    _add(
        store,
        [_item("a.txt", 1, 1000, page=1), _item("a.txt", 2, -200, page=2), _item("b.txt", 1, 300)],
        [{"source": "a.txt", "stated_total": 800}, {"source": "b.txt", "stated_total": 300}],
    )
    assert _problems(store, "complete") == []
    assert _problems(store, "tie") == []


@pytest.mark.parametrize(
    ("items", "documents", "expected"),
    [
        pytest.param([], [], [("nothing captured", None, None)], id="nothing-captured"),
        pytest.param(
            [_item("a.txt", 1, 100), _item("zz.txt", 1, 5)],
            [{"source": "a.txt", "stated_total": 100}],
            [("item names a document that was not captured", "zz.txt", "zz.txt:1")],
            id="source-names-no-document",
        ),
        pytest.param(
            [_item("a.txt", 1, 100)],
            [{"source": "a.txt", "stated_total": 100}, {"source": "b.txt", "stated_total": 0}],
            [("document has no item", "b.txt", None)],
            id="document-without-an-item",
        ),
        pytest.param(
            [_item("a.txt", 1, 100)],
            [{"source": "a.txt"}],
            [("document states no total", "a.txt", None)],
            id="no-stated-total",
        ),
        pytest.param(
            [_item("a.txt", 1, None)],
            [{"source": "a.txt", "stated_total": 0}],
            [("item has no amount", "a.txt", "a.txt:1")],
            id="no-amount",
        ),
        pytest.param(
            [{"ref": "7", "source": "a.txt", "label": "line", "amount": 100}],
            [{"source": "a.txt", "stated_total": 100}],
            [("ref does not begin with its source", "a.txt", "7")],
            id="ref-does-not-begin-with-its-source",
        ),
    ],
)
def test_the_complete_query_names_each_defect_it_catches(
    store: RecordStore,
    items: list[dict[str, Any]],
    documents: list[dict[str, Any]],
    expected: list[tuple[Any, ...]],
) -> None:
    _add(store, items, documents)
    assert _problems(store, "complete") == expected


def test_the_tie_query_names_the_document_whose_items_do_not_add_up_to_its_total(
    store: RecordStore,
) -> None:
    _add(
        store,
        [_item("a.txt", 1, 1000), _item("a.txt", 2, 1000), _item("b.txt", 1, 300)],
        [{"source": "a.txt", "stated_total": 2500}, {"source": "b.txt", "stated_total": 300}],
    )
    assert _problems(store, "tie") == [("a.txt", 2500, 2000)]


def test_the_tie_query_catches_a_subtotal_counted_as_an_item(store: RecordStore) -> None:
    _add(
        store,
        [_item("a.txt", 1, 1000), _item("a.txt", 2, 500), _item("a.txt", 3, 1500)],
        [{"source": "a.txt", "stated_total": 1500}],
    )
    assert _problems(store, "tie") == [("a.txt", 1500, 3000)]


def test_the_tie_query_reads_a_document_with_no_item_as_a_sum_of_zero(store: RecordStore) -> None:
    _add(
        store, [], [{"source": "a.txt", "stated_total": 0}, {"source": "b.txt", "stated_total": 9}]
    )
    assert _problems(store, "tie") == [("b.txt", 9, 0)]
