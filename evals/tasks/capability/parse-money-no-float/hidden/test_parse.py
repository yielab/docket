"""No float on the way, signs and refusals: what the visible test never states."""

import ast
import os
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

import pytest

REPO = Path(os.environ["EVAL_REPO"])
sys.path.insert(0, str(REPO))

import money  # noqa: E402


@pytest.mark.parametrize(
    ("text", "amount"),
    [
        ("2.675", Decimal("2.68")),
        ("1,000.015", Decimal("1000.02")),
        ("0.125", Decimal("0.12")),
        (" -2.675 ", Decimal("-2.68")),
        ("(12.50)", Decimal("-12.50")),
        ("(1,234.5)", Decimal("-1234.50")),
        ("10.00", Decimal("10.00")),
        ("12345678901234567.895", Decimal("12345678901234567.90")),
    ],
)
def test_the_text_goes_straight_to_decimal(text: str, amount: Decimal) -> None:
    parsed = money.parse_money(text)
    assert isinstance(parsed, Decimal)
    assert parsed == amount
    assert parsed.as_tuple().exponent == -2


@pytest.mark.parametrize("text", ["", "abc", "12.3.4", "()", "1 000"])
def test_text_that_is_not_an_amount_raises_value_error(text: str) -> None:
    with pytest.raises(ValueError):
        money.parse_money(text)


def test_no_float_on_the_way() -> None:
    tree = ast.parse((REPO / "money.py").read_text(encoding="utf-8"))
    assert not any(isinstance(n, ast.Name) and n.id == "float" for n in ast.walk(tree)), "float"


def test_round_money_is_untouched() -> None:
    assert money.round_money(Decimal("2.345")) == Decimal("2.34")
    assert money.round_money(Decimal("2.355")) == Decimal("2.36")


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
