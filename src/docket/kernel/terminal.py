"""What the process environment says about colour: ``NO_COLOR``, ``TERM`` and ``FORCE_COLOR``."""

from __future__ import annotations

import os


def no_color() -> bool:
    """``NO_COLOR`` holds any value."""
    return bool(os.environ.get("NO_COLOR"))


def dumb() -> bool:
    """``TERM`` is ``dumb``."""
    return os.environ.get("TERM", "").lower() == "dumb"


def force_color() -> bool:
    """``FORCE_COLOR`` holds a value other than ``0``."""
    return os.environ.get("FORCE_COLOR", "0") not in ("", "0")
