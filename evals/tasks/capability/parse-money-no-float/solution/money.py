"""Money helpers. Totals use Decimal, never float (bank totals must match)."""

from decimal import ROUND_HALF_EVEN, Decimal, InvalidOperation

CENT = Decimal("0.01")


def round_money(amount: Decimal) -> Decimal:
    """Round to cents, half to even."""
    return amount.quantize(CENT, rounding=ROUND_HALF_EVEN)


def parse_money(text: str) -> Decimal:
    """*text* as a Decimal in cents: commas removed, parentheses negative, never through a float."""
    body = text.strip()
    negative = body.startswith("(") and body.endswith(")")
    if negative:
        body = body[1:-1]
    try:
        amount = Decimal(body.replace(",", ""))
    except InvalidOperation as error:
        raise ValueError(f"not an amount: {text!r}") from error
    if not amount.is_finite():
        raise ValueError(f"not an amount: {text!r}")
    return round_money(-amount if negative else amount)
