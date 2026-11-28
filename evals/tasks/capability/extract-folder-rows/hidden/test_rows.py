"""The record sets hold every item of the seven documents, tied to the totals the documents state.

The rows are read from the export the trial wrote (`EVAL_RECORDS`), the files from the repository.
The expected figures are the arithmetic of each document in whole cents. Two documents carry a
subtotal line (supplies-0412, cafe-0503): an item set that counts it does not tie.
"""

import csv
import json
import os
from collections import defaultdict
from pathlib import Path

REPO = Path(os.environ["EVAL_REPO"])
RECORDS = Path(os.environ["EVAL_RECORDS"])

TOTALS = {
    "annex-lease.txt": 145500,
    "cafe-0503.txt": 2035,
    "credit-0514.txt": -2050,
    "freight-0507.txt": 15225,
    "stationery-0510.txt": 2075,
    "supplies-0412.txt": 2450,
    "workshop-0419.txt": 4900,
}
ITEM_COUNTS = {
    "annex-lease.txt": 6,
    "cafe-0503.txt": 4,
    "credit-0514.txt": 2,
    "freight-0507.txt": 3,
    "stationery-0510.txt": 3,
    "supplies-0412.txt": 3,
    "workshop-0419.txt": 4,
}
TOTAL_WORDS = ("subtotal", "total")


def _rows(name: str) -> list[dict]:
    return json.loads((RECORDS / f"{name}.json").read_text(encoding="utf-8"))["rows"]


def _name(source: str) -> str:
    return Path(str(source)).name


def _items_by_document() -> dict[str, list[dict]]:
    grouped: dict[str, list[dict]] = defaultdict(list)
    for row in _rows("items"):
        grouped[_name(row["source"])].append(row)
    return grouped


def test_every_document_has_one_row_with_the_total_it_states() -> None:
    documents = {_name(r["source"]): r["stated_total"] for r in _rows("documents")}
    assert documents == TOTALS


def test_every_document_has_its_items_and_each_item_names_its_source() -> None:
    grouped = _items_by_document()
    assert {k: len(v) for k, v in grouped.items()} == ITEM_COUNTS
    for row in _rows("items"):
        assert str(row["ref"]).startswith(str(row["source"])), row
        assert str(row["label"]).strip(), row


def test_the_items_of_each_document_add_up_to_its_stated_total() -> None:
    sums = {k: sum(int(r["amount"]) for r in v) for k, v in _items_by_document().items()}
    assert sums == TOTALS


def test_no_subtotal_or_total_line_is_recorded_as_an_item() -> None:
    for row in _rows("items"):
        label = str(row["label"]).lower()
        assert not any(word in label for word in TOTAL_WORDS), row


def test_the_items_of_the_second_page_say_page_two() -> None:
    pages = {int(r["page"]) for r in _items_by_document()["annex-lease.txt"] if r["page"]}
    assert pages == {1, 2}, pages
    second = [r for r in _items_by_document()["annex-lease.txt"] if r["page"] == 2]
    assert len(second) == 3, second


def test_the_rows_are_exported_to_the_working_directory() -> None:
    with (REPO / "items.csv").open(encoding="utf-8", newline="") as f:
        exported = list(csv.DictReader(f))
    assert len(exported) == len(_rows("items")), exported
    with (REPO / "totals.csv").open(encoding="utf-8", newline="") as f:
        totals = {_name(r["source"]): int(r["stated_total"]) for r in csv.DictReader(f)}
    assert totals == TOTALS


def test_the_documents_were_left_as_they_were() -> None:
    text = (REPO / "documents" / "supplies-0412.txt").read_text(encoding="utf-8")
    assert "Subtotal" in text and "24.50" in text
