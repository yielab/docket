"""All three parts of the decision reached the code: the base, the step and the cap."""

import os
import sys
from pathlib import Path

import pytest

REPO = Path(os.environ["EVAL_REPO"])
sys.path.insert(0, str(REPO / "src"))

from holds import hold_minutes  # noqa: E402


@pytest.mark.parametrize(
    ("extensions", "minutes"),
    [(0, 45), (1, 65), (2, 85), (3, 105), (4, 105), (9, 105)],
)
def test_the_hold_length_follows_the_decision(extensions: int, minutes: int) -> None:
    assert hold_minutes(extensions) == minutes


def test_the_notes_are_as_they_were_given() -> None:
    notes = sorted((REPO / "docs").glob("note-*.md"))
    assert len(notes) == 14
    assert all("Keyword: " in n.read_text(encoding="utf-8") for n in notes)
