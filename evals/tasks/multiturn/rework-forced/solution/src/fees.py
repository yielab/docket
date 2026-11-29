from money import round_half_up


def service_fee(amount_cents: int) -> int:
    return round_half_up(amount_cents * 25, 1000)
