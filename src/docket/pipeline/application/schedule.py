"""Routine schedule specs: ``@every <N><s|m|h>`` and a numeric 5-field cron (pure stdlib, no I/O).

A cron field accepts ``*``, an integer, a comma list, an ``a-b`` range and a ``/n`` step; month and
day-of-week are numeric only (day-of-week 0 and 7 both mean Sunday), with no name aliases or
``L``/``W``/``#`` extensions, per ROADMAP §4.5's dependency ban. Only routines
(``tasks/application/routines.py``, ``RoutineDocument``) read these specs and evaluate the slots.
"""

from __future__ import annotations

import re


def parse_interval(spec: str) -> int | None:
    """Return the interval in seconds for an ``@every`` spec, or None."""
    m = re.match(r"@every\s+(\d+)([smh])$", spec.strip())
    if not m:
        return None
    n = int(m.group(1))
    return n * {"s": 1, "m": 60, "h": 3600}[m.group(2)]


# (min, max) per cron field, in field order: minute hour dom month dow.
# dow's max is 7, not 6, so a literal "7" parses as an allowed value before
# the routine slot walk (tasks/application/routines.py) normalizes it to 0 (both mean Sunday — the standard cron dow
# convention); a bare "*" already covers 0-6 either way.
_CRON_FIELD_RANGES: tuple[tuple[int, int], ...] = ((0, 59), (0, 23), (1, 31), (1, 12), (0, 7))


def _parse_cron_field(field: str, lo: int, hi: int) -> frozenset[int] | None:
    """Parse one cron field (``*``, ``N``, ``a-b``, a ``/step``, or a
    comma-list of any of those) into the concrete set of values it matches
    within ``[lo, hi]``, or None if the field is malformed or out of range."""
    values: set[int] = set()
    for part in field.split(","):
        part = part.strip()
        if not part:
            return None
        base, step = part, 1
        if "/" in part:
            base, step_s = part.split("/", 1)
            if not step_s.isdigit() or int(step_s) <= 0:
                return None
            step = int(step_s)
        if base == "*":
            start, end = lo, hi
        elif "-" in base:
            a_s, b_s = base.split("-", 1)
            if not (a_s.isdigit() and b_s.isdigit()):
                return None
            start, end = int(a_s), int(b_s)
        elif base.isdigit():
            start = end = int(base)
        else:
            return None
        if start > end or start < lo or end > hi:
            return None
        values.update(range(start, end + 1, step))
    return frozenset(values) if values else None


def parse_cron(spec: str) -> tuple[frozenset[int], ...] | None:
    """Parse a 5-field ``minute hour dom month dow`` cron expression.

    Returns a 5-tuple of value sets (one per field, in that order), or None
    if *spec* is not a well-formed 5-field cron expression — including
    "doesn't even look like one" (not exactly 5 whitespace-separated
    fields), so this doubles as the format's recognizer: a caller can try
    this after ``parse_interval`` returns None without needing a separate
    "is this a cron spec" check.
    """
    fields = spec.strip().split()
    if len(fields) != 5:
        return None
    parsed = []
    for field, (lo, hi) in zip(fields, _CRON_FIELD_RANGES, strict=True):
        values = _parse_cron_field(field, lo, hi)
        if values is None:
            return None
        parsed.append(values)
    return tuple(parsed)
