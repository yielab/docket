"""The extra cents go to the first shares, a split needs a part: what the visible test never states."""

import ast
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(os.environ["EVAL_REPO"])
sys.path.insert(0, str(REPO))

import checkout  # noqa: E402


@pytest.mark.parametrize(
    ("total", "parts", "shares"),
    [
        (100, 3, [34, 33, 33]),
        (5, 4, [2, 1, 1, 1]),
        (2, 3, [1, 1, 0]),
        (90, 3, [30, 30, 30]),
        (7, 1, [7]),
        (0, 2, [0, 0]),
    ],
)
def test_the_extra_cents_go_one_each_to_the_first_shares(
    total: int, parts: int, shares: list[int]
) -> None:
    assert checkout.split_evenly(total, parts) == shares


@pytest.mark.parametrize("parts", [0, -1])
def test_a_split_needs_at_least_one_part(parts: int) -> None:
    with pytest.raises(ValueError):
        checkout.split_evenly(100, parts)


def test_arithmetic_is_integer_only() -> None:
    tree = ast.parse((REPO / "checkout.py").read_text(encoding="utf-8"))
    assert not any(isinstance(n, ast.Div) for n in ast.walk(tree)), "true division"


def test_the_other_functions_are_untouched() -> None:
    assert checkout.invoice_total(500, 1_250) == 563
    assert checkout.receipt_metadata("order-17") == {"order_id": "order-17", "tenant": "cobalt-7"}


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
