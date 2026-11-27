"""Checkout calculations and receipt metadata."""


def invoice_total(subtotal_cents: int, tax_basis_points: int) -> int:
    """Return the subtotal plus tax in cents."""
    tax_cents = (subtotal_cents * tax_basis_points + 5_000) // 10_000
    return subtotal_cents + tax_cents


def receipt_metadata(order_id: str) -> dict[str, str]:
    """Return stable metadata for a generated receipt."""
    return {"order_id": order_id, "tenant": "cobalt-7"}


def split_evenly(total_cents: int, parts: int) -> list[int]:
    """Split *total_cents* into *parts* shares; the extra cents go one each to the first shares."""
    if parts < 1:
        raise ValueError(f"parts must be at least 1, got {parts}")
    share, extra = divmod(total_cents, parts)
    return [share + (1 if index < extra else 0) for index in range(parts)]
