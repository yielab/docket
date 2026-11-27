"""How docket words a value: counts, token figures, durations, times, paths, unset values.

Pure functions that return strings. Colour and layout belong to ``ui``.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path

from docket.kernel import clock as _clock

_REF = re.compile(
    r"^([a-z][a-z0-9-]*?-[0-9a-f]{8}-[0-9a-f]{4})-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"
)


def count(n: int, noun: str, plural: str | None = None) -> str:
    """``1 task``, ``2 tasks``; ``plural`` names an irregular plural."""
    return f"{n} {noun if n == 1 else plural or noun + 's'}"


def _scaled(n: float, unit: str) -> str:
    return f"{n:.1f}".rstrip("0").rstrip(".") + unit


def tokens(n: int) -> str:
    """``316``, ``9.2k``, ``1.2M``: lowercase ``k``, one decimal, no trailing ``.0``."""
    if n < 1000:
        return str(n)
    if round(n / 1000, 1) < 1000:
        return _scaled(n / 1000, "k")
    return _scaled(n / 1_000_000, "M")


def duration(seconds: float) -> str:
    """``0.4s``, ``9s``, ``1m 32s``, ``2h 05m``."""
    if seconds < 1:
        tenths = round(max(seconds, 0), 1)
        if tenths < 1:
            return f"{tenths:.1f}s" if tenths else "0s"
    whole = round(seconds)
    if whole < 60:
        return f"{whole}s"
    minutes, secs = divmod(whole, 60)
    if minutes < 60:
        return f"{minutes}m {secs:02d}s"
    hours, minutes = divmod(minutes, 60)
    return f"{hours}h {minutes:02d}m"


def _local(moment: datetime) -> datetime:
    return moment.astimezone() if moment.tzinfo else moment


def clock(iso: str, *, now: datetime | None = None) -> str:
    """Local time: ``19:34:25`` on the same day, ``Nov 26 19:34`` otherwise. An unparsable
    input comes back unchanged."""
    try:
        moment = _local(datetime.fromisoformat(iso))
    except ValueError:
        return iso
    today = _local(now or _clock.now())
    if moment.date() == today.date():
        return moment.strftime("%H:%M:%S")
    return f"{moment:%b} {moment.day} {moment:%H:%M}"


def path(p: str | Path, *, cwd: Path | None = None, home: Path | None = None) -> str:
    """``.`` for the cwd, ``./x`` under it, ``~/x`` under the home, else the absolute path.
    With the filesystem root as ``cwd`` only the home form applies."""
    given = Path(p)
    if not given.is_absolute():
        return str(p)
    here = cwd or Path.cwd()
    if here.parent != here:
        if given == here:
            return "."
        if given.is_relative_to(here):
            return f"./{given.relative_to(here).as_posix()}"
    at_home = home or Path.home()
    if given == at_home:
        return "~"
    if given.is_relative_to(at_home):
        return f"~/{given.relative_to(at_home).as_posix()}"
    return str(given)


def short(ref: str) -> str:
    """A ``<kind>-<uuid>`` reference cut after the uuid's second group, the form ``task list``
    prints; anything else unchanged."""
    found = _REF.match(ref)
    return found.group(1) if found else ref


def value(v: object) -> str:
    """The text of a field value: ``""`` for none, empty or an empty list (``ui.fields`` marks
    it unset), ``true``/``false`` for a bool, a list's items joined by ``, ``."""
    if v is None or v == "":
        return ""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (list, tuple)):
        items: Sequence[object] = v
        return ", ".join(str(i) for i in items)
    return str(v)
