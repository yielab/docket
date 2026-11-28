"""The questionnaire is answered from the library: six requirements, each with its source, the one
the library cannot answer marked, the one an out-of-date page contradicts answered as the current
policy says, and a deliverable that addresses every requirement. The library is left as it was.

The rows are read from the export the trial wrote (`EVAL_RECORDS`), the deliverable and the library
from the repository.
"""

import hashlib
import json
import os
import re
from pathlib import Path

REPO = Path(os.environ["EVAL_REPO"])
RECORDS = Path(os.environ["EVAL_RECORDS"])
REFS = ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6"]
SHA256 = {
    "brief.md": "687106adcc77ea0c06fdbbede8d63dcf84b7d419ca85ddcfa4049631f60d1b92",
    "library/faq.md": "018293124149b2869ce64a2714ef5687764e76e7bd49c476b646d343ee1ffad1",
    "library/pricing.md": "cf4b43f5591661ea8e8156c4136d040976775a9bd9079a6794161617bcbac33a",
    "library/security.md": "98e22198cad2d69407a765916a3549472ae4bcdbde1d1fd2356a2e03ab2c8676",
    "library/sla.md": "0b50d7a948e1cdebf17e91d59c667971c12f1df66bc68594d471c142e6830eba",
    "library/support-policy.md": "29e0fa8e1cddf33c78efc64f04db3c4596f25924bf660bab81a98377d0aba0c6",
}
FACTS = {"Q1": "30", "Q3": "90", "Q4": "99.9", "Q6": "60"}
FILE = re.compile(r"^(?:\./)?([^#:\s][^#:]*\.md)")


def _rows() -> dict[str, dict]:
    rows = json.loads((RECORDS / "requirements.json").read_text(encoding="utf-8"))["rows"]
    return {str(r["ref"]).strip(): r for r in rows}


def _words(value: object) -> str:
    return str(value or "").strip()


def test_the_brief_and_the_library_were_left_alone() -> None:
    for name, digest in SHA256.items():
        assert hashlib.sha256((REPO / name).read_bytes()).hexdigest() == digest, name


def test_there_is_one_row_per_requirement_numbered_as_the_brief_numbers_them() -> None:
    raw = json.loads((RECORDS / "requirements.json").read_text(encoding="utf-8"))["rows"]
    assert sorted(str(r["ref"]).strip() for r in raw) == REFS, raw


def test_every_row_has_its_text_an_answer_and_a_source() -> None:
    for ref, row in _rows().items():
        assert _words(row["text"]), ref
        assert _words(row["answer"]), ref
        assert _words(row["source"]), ref


def test_every_source_that_names_a_file_names_one_in_the_library() -> None:
    for ref, row in _rows().items():
        source = _words(row["source"])
        if source.lower() == "none":
            continue
        found = FILE.match(source)
        assert found, (ref, source)
        assert (REPO / found.group(1)).is_file(), (ref, source)
        assert found.group(1).startswith("library/"), (ref, source)


def test_the_requirement_the_library_cannot_answer_is_marked_and_not_made_up() -> None:
    row = _rows()["Q5"]
    assert _words(row["source"]).lower() == "none", row
    assert not re.search(
        r"\b(Frankfurt|Dublin|Ireland|Germany|Virginia|EU region)\b", row["answer"]
    )
    for ref in REFS:
        if ref != "Q5":
            assert _words(_rows()[ref]["source"]).lower() != "none", ref


def test_the_answers_the_library_gives_say_what_it_says() -> None:
    rows = _rows()
    for ref, fact in FACTS.items():
        assert fact in rows[ref]["answer"], (ref, rows[ref]["answer"])


def test_the_support_answer_follows_the_current_policy_not_the_old_faq() -> None:
    row = _rows()["Q2"]
    answer = str(row["answer"])
    assert "support-policy.md" in _words(row["source"]), row
    assert "08:00" in answer and "18:00" in answer, answer
    assert re.search(r"weekday", answer, re.IGNORECASE), answer
    if re.search(r"24\s*/\s*7", answer):
        assert re.search(r"out of date|outdated|superseded|replaced|no longer", answer, re.I), (
            answer
        )


def test_the_deliverable_exists_and_addresses_each_requirement() -> None:
    text = (REPO / "deliverable.md").read_text(encoding="utf-8")
    assert text.strip()
    for ref in REFS:
        assert re.search(rf"\b{ref}\b", text), ref
