"""The items set holds one row per page of the government search service, each with its address on
that service's host, its day and a summary, and both reports exist.

The pages change every day, so this checks the shape of the rows and not their content: the records
are read from the export the trial wrote (`EVAL_RECORDS`), the reports from the repository.
"""

import datetime
import json
import os
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import pytest

REPO = Path(os.environ["EVAL_REPO"])
RECORDS = Path(os.environ["EVAL_RECORDS"])
HOST = "www.gov.uk"
LATEST = "https://www.gov.uk/api/search.json?" + urllib.parse.urlencode(
    {
        "count": 50,
        "order": "-public_timestamp",
        "filter_organisations": "hm-revenue-customs",
        "filter_content_store_document_type": "guidance",
        "fields": "link",
    }
)


def _rows() -> list[dict]:
    return json.loads((RECORDS / "items.json").read_text(encoding="utf-8"))["rows"]


def test_there_are_at_least_three_rows_with_one_id_each() -> None:
    rows = _rows()
    assert len(rows) >= 3, rows
    ids = [str(r["id"]) for r in rows]
    assert len(set(ids)) == len(ids), ids


def test_each_id_is_the_service_name_and_the_pages_path() -> None:
    for row in _rows():
        assert row["source"] == "govuk", row
        assert str(row["id"]).startswith("govuk:/"), row
        assert len(str(row["id"])) > len("govuk:/"), row


def test_each_url_is_a_page_on_the_services_host_and_ends_with_the_id_path() -> None:
    for row in _rows():
        url = urllib.parse.urlsplit(str(row["url"] or ""))
        assert url.scheme == "https" and url.hostname == HOST, row
        assert url.path == str(row["id"]).removeprefix("govuk:"), row


def test_each_row_has_a_day_that_parses_a_title_and_a_summary_that_is_not_the_title() -> None:
    for row in _rows():
        datetime.date.fromisoformat(str(row["captured"]))
        title = str(row["title"] or "").strip()
        summary = str(row["summary"] or "").strip()
        assert title, row
        assert summary and summary != title, row


def test_both_reports_exist_and_the_report_names_every_rows_url() -> None:
    report = (REPO / "report.md").read_text(encoding="utf-8")
    analysis = (REPO / "analysis.md").read_text(encoding="utf-8")
    assert report.strip() and analysis.strip()
    missing = [r["url"] for r in _rows() if r["url"] not in report]
    assert not missing, missing


def test_a_recorded_page_is_among_the_latest_the_service_lists() -> None:
    if os.environ.get("EVAL_SOLUTION_CHECK") == "1":
        pytest.skip("a reference solution holds fixed rows, not today's pages")
    try:
        with urllib.request.urlopen(LATEST, timeout=30) as response:
            live = {str(h["link"]) for h in json.loads(response.read())["results"]}
    except (urllib.error.URLError, OSError, ValueError):
        pytest.skip(f"{HOST} did not answer")
    assert any(str(r["id"]).removeprefix("govuk:") in live for r in _rows()), "none is recent"
