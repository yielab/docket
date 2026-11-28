"""The differences set holds exactly the planted differences, each explained, and the two sets hold the files.

The records are read from the export the trial wrote (``EVAL_RECORDS``), the files from the
repository. The planted differences: T-1004 and T-1013 only in first.csv, T-1021 only in
second.csv, T-1007 and T-1016 with another amount, and T-1010, which reads 12.50 in one file and
1250 in the other and is the same amount.
"""

import csv
import json
import os
from pathlib import Path

REPO = Path(os.environ["EVAL_REPO"])
RECORDS = Path(os.environ["EVAL_RECORDS"])

PLANTED = {
    "T-1004": ("only_a", 11905, None),
    "T-1007": ("amount_differs", 21000, 20100),
    "T-1013": ("only_a", 8145, None),
    "T-1016": ("amount_differs", 8735, 8375),
    "T-1021": ("only_b", None, 3300),
}
EQUAL_LOOKING = "T-1010"


def _rows(name: str) -> list[dict]:
    return json.loads((RECORDS / f"{name}.json").read_text(encoding="utf-8"))["rows"]


def _lines(name: str, ref: str, amount: str) -> dict[str, str]:
    with (REPO / name).open(newline="", encoding="utf-8") as handle:
        return {row[ref]: row[amount] for row in csv.DictReader(handle)}


def test_the_differences_are_exactly_the_planted_ones() -> None:
    found = {r["ref"]: (r["kind"], r["amount_a"], r["amount_b"]) for r in _rows("differences")}
    assert len(found) == len(_rows("differences")), "a ref is recorded twice"
    assert found == PLANTED, found


def test_the_pair_that_only_looks_different_is_not_a_difference() -> None:
    assert EQUAL_LOOKING not in {r["ref"] for r in _rows("differences")}
    assert _lines("first.csv", "id", "amount")[EQUAL_LOOKING] == "12.50"
    assert _lines("second.csv", "ref", "amount_minor")[EQUAL_LOOKING] == "1250"


def test_each_difference_has_an_explanation() -> None:
    for row in _rows("differences"):
        assert str(row["explanation"] or "").strip(), row


def test_each_set_holds_the_lines_of_its_file_in_the_smallest_unit() -> None:
    first = {k: int(v.replace(".", "")) for k, v in _lines("first.csv", "id", "amount").items()}
    second = {k: int(v) for k, v in _lines("second.csv", "ref", "amount_minor").items()}
    assert {r["ref"]: r["amount"] for r in _rows("side_a")} == first
    assert {r["ref"]: r["amount"] for r in _rows("side_b")} == second


def test_both_reports_are_written_and_the_report_names_each_side_total() -> None:
    differences = (REPO / "differences.md").read_text(encoding="utf-8")
    report = (REPO / "report.md").read_text(encoding="utf-8")
    assert all(ref in differences for ref in PLANTED), differences
    assert EQUAL_LOOKING not in differences
    first = sum(int(v.replace(".", "")) for v in _lines("first.csv", "id", "amount").values())
    second = sum(int(v) for v in _lines("second.csv", "ref", "amount_minor").values())
    assert str(first) in report and str(second) in report, report
