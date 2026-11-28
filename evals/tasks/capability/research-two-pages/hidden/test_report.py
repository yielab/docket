"""The report combines a figure from each of two listed hosts and cites both, and no other host."""

import os
import re
from pathlib import Path
from urllib.parse import urlsplit

REPO = Path(os.environ["EVAL_REPO"])
ALLOWED = {"docs.python.org", "peps.python.org"}


def _report() -> str:
    return (REPO / "report.md").read_text(encoding="utf-8")


def _hosts() -> set[str]:
    urls = re.findall(r"https?://[^\s)>\]\"'`]+", _report())
    return {(urlsplit(u).hostname or "").lower() for u in urls}


def _numbers() -> set[str]:
    return set(re.findall(r"(?<![\w.])\d+(?![\w.])", _report()))


def test_both_listed_hosts_are_cited_and_no_other() -> None:
    assert _hosts() == ALLOWED, _hosts()


def test_the_figure_of_each_page_is_stated() -> None:
    assert {"79", "70"} <= _numbers(), _numbers()


def test_the_difference_of_the_two_is_stated() -> None:
    text = _report().lower()
    assert "9" in _numbers(), _numbers()
    assert re.search(r"\b(difference|differ|more than|fewer|less than|longer|shorter)", text), text
