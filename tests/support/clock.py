"""A clock held on one UTC day, for a test that pins a whole hop message."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime

from docket.kernel.clock import use_clock

DAY = "2026-11-28"
TODAY = f"Today is {DAY} (UTC)."


class _HeldClock:
    def __init__(self, day: str) -> None:
        self._moment = datetime.fromisoformat(f"{day}T23:59:59+00:00").astimezone(UTC)

    def now(self) -> datetime:
        return self._moment

    def monotonic(self) -> float:
        return 0.0


@contextmanager
def on_day(day: str = DAY) -> Iterator[None]:
    """Run the block with the clock on *day* (UTC), `YYYY-MM-DD`."""
    with use_clock(_HeldClock(day)):
        yield
