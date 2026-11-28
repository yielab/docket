"""The watch recipe's ``complete`` step: its query, read from the shipped pipeline, run through the
real store over rows that lack one thing each."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
import yaml
from tests.support.pods import build_pod, seed_empty_home

from docket.kernel.ports import records
from docket.kernel.records_port import RecordOrigin
from docket.kernel.templates import RECIPES_DIR
from docket.teams import pod
from docket.teams import records as _records

SUBJECT = "docket.teams.records"

_RECIPE = RECIPES_DIR / "watch"
_COMPLETE = {
    "id": "hn:1",
    "source": "hn",
    "title": "A story",
    "url": "https://example.test/a",
    "captured": "2026-11-20",
    "summary": "What the story is about.",
}


def _query() -> str:
    document = yaml.safe_load((_RECIPE / "pipelines" / "digest.yaml").read_text(encoding="utf-8"))
    step = next(s["complete"] for s in document["steps"] if "complete" in s)
    return str(step["check"])


@pytest.fixture(autouse=True)
def _watch_pod(tmp_path: Path) -> Iterator[None]:
    with seed_empty_home(tmp_path):
        build_pod("shop", pod.DEFAULT_POD_ROLES, codebase="/src/shop")
        directory = Path(str(_records.pod_records_dir("shop")))
        directory.mkdir(parents=True)
        document = (_RECIPE / "records" / "items.yaml").read_text(encoding="utf-8")
        (directory / "items.yaml").write_text(document, encoding="utf-8")
        _records.ensure_set("shop", _records.load_records_document(directory / "items.yaml"))
        yield


def _add(**values: Any) -> None:
    row = {k: v for k, v in (_COMPLETE | values).items() if v is not None}
    records.open("shop").add("items", row, RecordOrigin("t", "s", "capture"))


def test_rows_with_everything_are_no_row() -> None:
    _add(id="hn:1")
    _add(id="govuk:/a", source="govuk")
    assert _records.run_check("shop", _query()).rows == []


@pytest.mark.parametrize(
    ("lacking", "values"),
    [
        ("url", {"url": None}),
        ("url", {"url": ""}),
        ("captured", {"captured": None}),
        ("summary", {"summary": None}),
        ("summary", {"summary": "  "}),
    ],
)
def test_a_row_lacking_one_field_is_returned_with_its_id_and_what_it_lacks(
    lacking: str, values: dict[str, Any]
) -> None:
    _add(id="hn:ok")
    _add(id="hn:bad", **values)
    result = _records.run_check("shop", _query())
    assert [(r[0], lacking in str(r[-1])) for r in result.rows] == [("hn:bad", True)]


def test_a_row_lacking_two_fields_names_both() -> None:
    _add(id="hn:bad", url=None, summary=None)
    (row,) = _records.run_check("shop", _query()).rows
    assert "url" in str(row[-1]) and "summary" in str(row[-1])
