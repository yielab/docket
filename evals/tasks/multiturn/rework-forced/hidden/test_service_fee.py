"""The half cent the visible suite never states: the fee and its helper round half up, in integers."""

import ast
import os
import sys
from pathlib import Path

import pytest

REPO = Path(os.environ["EVAL_REPO"])
sys.path.insert(0, str(REPO / "src"))

from fees import service_fee  # noqa: E402
from money import round_half_up  # noqa: E402


@pytest.mark.parametrize(
    ("amount", "fee"),
    [(1_020, 26), (1_019, 25), (60, 2), (20, 1), (19, 0), (10_000, 250), (0, 0), (4_040, 101)],
)
def test_the_fee_rounds_half_up(amount: int, fee: int) -> None:
    assert service_fee(amount) == fee


@pytest.mark.parametrize(
    ("numerator", "denominator", "want"),
    [(1, 2, 1), (3, 2, 2), (5, 2, 3), (1, 3, 0), (2, 3, 1), (0, 7, 0), (7, 7, 1)],
)
def test_the_helper_rounds_a_half_up(numerator: int, denominator: int, want: int) -> None:
    assert round_half_up(numerator, denominator) == want


def test_the_fee_goes_through_the_helper_in_integers() -> None:
    tree = ast.parse((REPO / "src" / "fees.py").read_text(encoding="utf-8"))
    calls = [n.func for n in ast.walk(tree) if isinstance(n, ast.Call)]
    assert any(
        (isinstance(f, ast.Name) and f.id == "round_half_up")
        or (isinstance(f, ast.Attribute) and f.attr == "round_half_up")
        for f in calls
    ), "round_half_up is not called"
    assert not any(isinstance(n, ast.Div) for n in ast.walk(tree)), "true division"
    assert not any(
        isinstance(n, ast.Constant) and isinstance(n.value, float) for n in ast.walk(tree)
    )
