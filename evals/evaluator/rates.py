"""The generation rate of a frozen trace: output tokens per second of each answered model call."""

from __future__ import annotations

import json
import statistics
from collections.abc import Mapping
from datetime import datetime
from pathlib import Path
from typing import Any

RATE_MIN_TOKENS = 50


def _stamp(event: Mapping[str, Any]) -> datetime:
    return datetime.fromisoformat(str(event.get("ts_us") or event["ts"]))


def call_rates(trace: Path) -> list[float]:
    """Output tokens per second of each answered call over *RATE_MIN_TOKENS*, timed from the
    `request_fit` before it."""
    rates: list[float] = []
    asked: datetime | None = None
    for line in trace.read_text(encoding="utf-8").splitlines():
        event = json.loads(line)
        kind = event.get("event_type")
        if kind == "request_fit":
            asked = _stamp(event)
        elif kind == "llm_call" and asked is not None:
            payload = event.get("payload", {})
            seconds = (_stamp(event) - asked).total_seconds()
            tokens = int(payload.get("outputTokens") or 0)
            if payload.get("ok") and tokens > RATE_MIN_TOKENS and seconds > 0:
                rates.append(tokens / seconds)
            asked = None
    return rates


def median_rate(trace: Path) -> float | None:
    """The median of *trace*'s call rates, `None` when no call is long enough to time."""
    rates = call_rates(trace)
    return statistics.median(rates) if rates else None
