def round_half_up(numerator: int, denominator: int) -> int:
    """Round numerator/denominator to the nearest integer; a half rounds up."""
    return (2 * numerator + denominator) // (2 * denominator)
