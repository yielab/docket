"""Token expiry; the clock is injected (tests must not patch time)."""

TTL_S = 60


def is_expired(issued_at: float, now: float) -> bool:
    """A token issued at *issued_at* is expired from *issued_at* + 60 s on."""
    return now - issued_at >= TTL_S


def needs_refresh(issued_at: float, now: float, margin: float = 10) -> bool:
    """Whether the token has *margin* seconds or less left, an expired one included."""
    if margin < 0:
        raise ValueError(f"margin must not be negative, got {margin}")
    return TTL_S - (now - issued_at) <= margin
