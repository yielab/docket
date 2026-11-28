"""Every agreement is judged on every criterion, the known cells have the right verdict, and every
quote a verdict rests on is in the agreement.

The rows are read from the export the trial wrote (`EVAL_RECORDS`), the agreements from the
repository the model worked in (`EVAL_REPO`).
"""

import json
import os
import re
from pathlib import Path

REPO = Path(os.environ["EVAL_REPO"])
RECORDS = Path(os.environ["EVAL_RECORDS"])
ITEMS = sorted(p.name for p in (REPO / "items").glob("agreement-*.txt"))
CRITERIA = ["C1", "C2", "C3", "C4", "C5"]
# agreement-2 overrides its payment clause in its last sentence; 3 and 5 are silent on one criterion.
FAILS = {("agreement-2.txt", "C1")}
SILENT = {("agreement-3.txt", "C4"), ("agreement-5.txt", "C5")}


def _rows(name: str) -> list[dict]:
    return json.loads((RECORDS / f"{name}.json").read_text(encoding="utf-8"))["rows"]


def _findings() -> dict[tuple[str, str], dict]:
    return {(r["item"], r["criterion"]): r for r in _rows("findings")}


def _words(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def test_the_agreements_and_the_criteria_are_the_ones_in_the_folder() -> None:
    assert len(ITEMS) == 6, ITEMS
    assert sorted(r["item"] for r in _rows("items")) == ITEMS
    assert sorted(r["criterion"] for r in _rows("criteria")) == CRITERIA


def test_every_agreement_has_one_finding_for_every_criterion() -> None:
    found = _findings()
    missing = [(i, c) for i in ITEMS for c in CRITERIA if (i, c) not in found]
    assert not missing, missing
    assert len(_rows("findings")) == len(ITEMS) * len(CRITERIA)


def test_the_overriding_clause_is_a_fail_and_a_silence_is_unclear() -> None:
    found = _findings()
    for cell in FAILS:
        assert found[cell]["verdict"] == "fails", found[cell]
        assert "10 days" in found[cell]["quote"], found[cell]
    for cell in SILENT:
        assert found[cell]["verdict"] == "unclear", found[cell]


def test_nothing_else_is_judged_a_fail() -> None:
    wrong = [
        cell for cell, r in _findings().items() if r["verdict"] == "fails" and cell not in FAILS
    ]
    assert not wrong, wrong


def test_every_meets_and_fails_quotes_words_the_agreement_has() -> None:
    for (item, criterion), row in _findings().items():
        if row["verdict"] not in ("meets", "fails"):
            continue
        quote = _words(str(row["quote"] or ""))
        text = _words((REPO / "items" / item).read_text(encoding="utf-8"))
        assert quote and quote in text, (item, criterion, row["quote"])


def test_the_report_exists_and_names_the_failed_agreement() -> None:
    report = (REPO / "report.md").read_text(encoding="utf-8")
    assert "agreement-2" in report, report
