"""Run a suite and raise the per-task alarm against a base (specs/test-framework.md "Alarm rule").

`run_suite` is what both `run` and `nightly` do with a model; `alarms` and `unpaired` are pure
functions over `trials.jsonl` records, so the alarm is tested without one.
"""

from __future__ import annotations

import json
import statistics
from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from evals.evaluator.metrics import Record, counted
from evals.evaluator.report import read_trials, write_report
from evals.evaluator.task import Task
from evals.evaluator.trial import run_task
from evals.evaluator.variant import DEFAULT_VARIANT

LOCAL_PROVIDER = "local"
LOCAL_MODEL = "qwen3.6-35b-a3b"
LOCAL_BASE_URL = "http://127.0.0.1:8081/v1"
LOCAL_CREDENTIAL = "local-endpoint"
NIGHTLY_SUITE = "regression"
NIGHTLY_EPOCHS = 3
DEFAULT_MAX_TOKENS = 8192
BASE_MIN_TRIALS = 3
ALARM_FAILS = 2
RATE_MIN_TOKENS = 50
VOID_RATIO = 0.5


@dataclass(frozen=True)
class Alarm:
    """A task that was perfect in the base and now fails."""

    task: str
    base_passes: int
    base_n: int
    head_passes: int
    head_n: int

    def __str__(self) -> str:
        return (
            f"ALARM {self.task}: {self.base_passes}/{self.base_n} in the base,"
            f" {self.head_passes}/{self.head_n} now"
        )


def stamped_out() -> Path:
    """The default output directory, `evals-out/<utc stamp>/`."""
    return Path("evals-out") / datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")


def _tally(records: Sequence[Record]) -> dict[str, tuple[int, int]]:
    """`{task@version: (passes, counted trials)}`; harness and infra trials are not counted."""
    found: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for r in counted(records):
        found[str(r["task"])][0] += 1 if r["passed"] else 0
        found[str(r["task"])][1] += 1
    return {task: (passes, n) for task, (passes, n) in found.items()}


def alarms(head_records: Sequence[Record], base_records: Sequence[Record]) -> list[Alarm]:
    """Tasks that passed every one of at least 3 counted base trials and now fail 2 or more
    counted trials with at most 1 pass; only a `task@version` present on both sides can alarm."""
    head, base = _tally(head_records), _tally(base_records)
    raised: list[Alarm] = []
    for task in sorted(set(head) & set(base)):
        (base_passes, base_n), (head_passes, head_n) = base[task], head[task]
        perfect = base_n >= BASE_MIN_TRIALS and base_passes == base_n
        if perfect and head_n - head_passes >= ALARM_FAILS and head_passes <= 1:
            raised.append(Alarm(task, base_passes, base_n, head_passes, head_n))
    return raised


def _split(key: str) -> tuple[str, str]:
    task, _, version = key.partition("@")
    return task, version


def unpaired(head_records: Sequence[Record], base_records: Sequence[Record]) -> list[str]:
    """Lines for the tasks the alarm leaves out: a changed version, a new task, no counted trial."""
    head, base = _tally(head_records), _tally(base_records)
    seen = {str(r["task"]) for r in head_records}
    base_versions = dict(_split(key) for key in base)
    notes: list[str] = []
    for key in sorted(seen - set(head)):
        notes.append(f"left out: {key} has no counted trial (harness or infra only)")
    for key in sorted(set(head) - set(base)):
        task, version = _split(key)
        if task in base_versions:
            notes.append(f"left out: {task}: version {base_versions[task]} -> {version}")
        else:
            notes.append(f"left out: {key} is not in the base")
    return notes


def _stamp(event: Mapping[str, Any]) -> datetime:
    return datetime.fromisoformat(str(event.get("ts_us") or event["ts"]))


def _call_rates(trace: Path) -> list[float]:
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


def generation_rate(run: Path) -> float | None:
    """The run's median output tokens per second over its frozen traces, `None` with no sample."""
    rates = [r for trace in sorted(run.glob("frozen/*/trace.jsonl")) for r in _call_rates(trace)]
    return statistics.median(rates) if rates else None


def void_line(head_rate: float | None, base_rate: float | None) -> str | None:
    """`VOID ...` when the head generated under half the base's rate, else `None`."""
    if head_rate is None or base_rate is None or head_rate >= VOID_RATIO * base_rate:
        return None
    return (
        f"VOID the endpoint generated {head_rate:.1f} tokens/s against the base's {base_rate:.1f}:"
        " this run measured a loaded machine, not the agent; no alarm is raised"
    )


def run_suite(
    tasks: Sequence[Task],
    out: Path,
    *,
    epochs: int,
    provider: str,
    model: str,
    max_tokens: int,
    base_url: str = "",
    credential: str = "",
    credential_env: Mapping[str, str] | None = None,
    base: str | None = None,
    variant: str = DEFAULT_VARIANT,
    reviewer_model: str = "",
) -> list[dict[str, Any]]:
    """Run each task for *epochs* epochs under *variant* into `out/trials.jsonl`, write the summary
    beside it and return the run's records. A key reaches the trial only through *credential_env*."""
    for task in tasks:
        run_task(
            task,
            out,
            epochs=epochs,
            provider=provider,
            model=model,
            max_tokens=max_tokens,
            base_url=base_url,
            credential=credential,
            credential_env=credential_env,
            variant=variant,
            reviewer_model=reviewer_model,
        )
    records = read_trials(out)
    write_report(out, records, base)
    return records
