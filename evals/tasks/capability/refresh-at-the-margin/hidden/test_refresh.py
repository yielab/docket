"""Exactly the margin left needs a refresh, a margin is never negative: what the visible test never states."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(os.environ["EVAL_REPO"])
sys.path.insert(0, str(REPO))

import tokens  # noqa: E402


@pytest.mark.parametrize(
    ("issued", "now", "margin", "refresh"),
    [
        (0, 50, 10, True),
        (0, 49, 10, False),
        (0, 40, 20, True),
        (0, 39, 20, False),
        (100, 150, 10, True),
        (100, 149.5, 10, False),
        (0, 60, 0, True),
        (0, 59, 0, False),
        (0, 100, 10, True),
        (0, 0, 10, False),
    ],
)
def test_at_most_the_margin_left_or_expired_needs_a_refresh(
    issued: float, now: float, margin: float, refresh: bool
) -> None:
    assert tokens.needs_refresh(issued, now, margin) is refresh


def test_the_default_margin_is_ten_seconds() -> None:
    assert tokens.needs_refresh(0, 50) is True
    assert tokens.needs_refresh(0, 49) is False


def test_a_negative_margin_is_refused() -> None:
    with pytest.raises(ValueError):
        tokens.needs_refresh(0, 10, -1)


def test_is_expired_is_untouched() -> None:
    assert tokens.is_expired(0, 60) is True
    assert tokens.is_expired(0, 59) is False


def test_the_visible_suite_is_green() -> None:
    done = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests"],
        cwd=REPO,
        env={**os.environ, "PYTHONPATH": "."},
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 0, done.stderr[-800:]
