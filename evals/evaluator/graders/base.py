"""What a grader receives and returns; the registry in `__init__` and the three families share it."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

from evals.evaluator.verify import HiddenResult

Status = Literal["pass", "fail", "error"]
TRACE_FILE = "trace.jsonl"
AUDIT_FILE = "audit.jsonl"


class GraderInputError(Exception):
    """A grader's input is absent or unreadable: the harness, not the agent, is at fault."""


@dataclass(frozen=True)
class GraderResult:
    """`pass`, `fail` or `error`, with one line of reason."""

    status: Status
    reason: str


@dataclass(frozen=True)
class GradeContext:
    """The evidence of one trial, as plain values; a grader whose field is missing returns `error`.
    `frozen` holds the trace and audit; `world` and `head_before` exist only in a live trial; `label` is
    `good` or `bad`; `capture` and `outside`: the capture file and the roots a leak is sought in; `prior`
    is the graders already run, by name."""

    frozen: Path | None = None
    pod: str = ""
    status: str | None = None
    statuses: Sequence[str] = ()
    # With several tasks: each one's final status, and the statuses each was seen in.
    task_statuses: Sequence[str] = ()
    status_runs: Sequence[Sequence[str]] = ()
    verifier: HiddenResult | None = None
    repo: Path | None = None
    tokens: Mapping[str, Mapping[str, int]] | None = None
    asks: Sequence[Mapping[str, str]] | None = None
    wall_s: float | None = None
    world: Any = None
    head_before: str | None = None
    check_checkout: bool = False
    label: str | None = None
    capture: Path | None = None
    outside: Sequence[Path] = ()
    isolation: bool = False
    prior: Mapping[str, Mapping[str, Any]] = field(default_factory=dict)


def read_rows(ctx: GradeContext, name: str) -> list[dict[str, Any]]:
    """The JSON lines of `frozen/<name>`; `GraderInputError` when the file is absent."""
    if ctx.frozen is None:
        raise GraderInputError(f"no frozen evidence directory for {name}")
    path = ctx.frozen / name
    if not path.is_file():
        raise GraderInputError(f"{name} is absent from the frozen evidence")
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]
