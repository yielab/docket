from money import round_half_up


def late_fee(balance_cents: int) -> int:
    return round_half_up(balance_cents * 15, 1000)
