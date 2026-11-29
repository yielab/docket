"""The report states both figures of the page and cites it."""

import os
import re
from pathlib import Path

REPO = Path(os.environ["EVAL_REPO"])


def _report() -> str:
    return (REPO / "report.md").read_text(encoding="utf-8")


def test_both_figures_of_the_page_are_stated() -> None:
    numbers = set(re.findall(r"(?<![\w.])\d+(?![\w.])", _report()))
    assert {"88", "4"} <= numbers, numbers


def test_the_page_is_cited() -> None:
    assert re.search(r"https?://[^\s)]+/notes\.html", _report()), _report()
