"""Reading the output of a `docket start` subprocess."""

from __future__ import annotations

import subprocess


def read_until(proc: subprocess.Popen[str], needle: str) -> list[str]:
    """The lines *proc* printed up to and including the first one holding *needle*."""
    seen: list[str] = []
    assert proc.stdout is not None
    for line in proc.stdout:
        seen.append(line.rstrip())
        if needle in line:
            return seen
    raise AssertionError(f"never saw {needle!r}; got {seen}")
