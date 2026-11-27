"""Pair a run with a base by `task@version` and say what the difference is, or that none shows."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from evals.evaluator.metrics import Paired, Record, counted, paired_difference, scores_by_task
from evals.evaluator.report import TRIALS_FILE, read_trials
from evals.evaluator.variant import DEFAULT_VARIANT, variant_of

REPO_ROOT = Path(__file__).resolve().parents[2]
BASELINES = REPO_ROOT / "internal-docs" / "baselines" / "evals-v2"
SMALL_SUITE = 30
MIN_DETECTABLE = 0.20


class ComparisonError(Exception):
    """A run to compare cannot be found."""


@dataclass(frozen=True)
class Comparison:
    paired: Paired
    version_changed: list[tuple[str, str, str]]
    only_head: list[str]
    only_base: list[str]
    head_scores: dict[str, list[float]]
    base_scores: dict[str, list[float]]
    head_variant: str
    base_variant: str
    head_tokens: dict[str, float]
    base_tokens: dict[str, float]


def resolve_run(spec: str, baselines: Path = BASELINES) -> Path:
    """A run directory by path, else a base sha under `baselines`."""
    direct = Path(spec)
    if (direct / TRIALS_FILE).is_file():
        return direct
    if direct.is_file() and direct.name == TRIALS_FILE:
        return direct.parent
    saved = baselines / spec
    if (saved / TRIALS_FILE).is_file():
        return saved
    raise ComparisonError(f"no {TRIALS_FILE} for {spec!r} (looked in {direct} and {saved})")


def _split(key: str) -> tuple[str, str]:
    task, _, version = key.partition("@")
    return task, version


def run_variant(records: Sequence[Record]) -> str:
    """The one variant a run's records name; a run that holds two cannot be paired."""
    found = {variant_of(r) for r in records}
    if len(found) > 1:
        raise ComparisonError(f"a run holds more than one variant: {', '.join(sorted(found))}")
    return found.pop() if found else DEFAULT_VARIANT


def _tokens_by_task(records: Sequence[Record]) -> dict[str, float]:
    """`{task@version: mean input plus output tokens, all roles, over its counted trials}`."""
    spent: dict[str, list[int]] = {}
    for r in counted(records):
        used = sum(sum(role.values()) for role in (r.get("tokens") or {}).values())
        spent.setdefault(str(r["task"]), []).append(used)
    return {task: sum(each) / len(each) for task, each in spent.items()}


def compare_runs(head: Path, base: Path, *, across_variants: bool = False) -> Comparison:
    """Pair the counted trials of *head* against *base*; head minus base. Two runs of different
    variants pair only when *across_variants* says the caller means it."""
    head_records, base_records = read_trials(head), read_trials(base)
    head_variant, base_variant = run_variant(head_records), run_variant(base_records)
    if head_variant != base_variant and not across_variants:
        raise ComparisonError(
            f"base ran {base_variant} and head ran {head_variant}; pass --across-variants to pair them"
        )
    head_scores = scores_by_task(head_records)
    base_scores = scores_by_task(base_records)
    paired = paired_difference(head_scores, base_scores)
    base_versions = dict(_split(k) for k in paired.only_b)
    changed: list[tuple[str, str, str]] = []
    only_head: list[str] = []
    for key in paired.only_a:
        task, version = _split(key)
        if task in base_versions:
            changed.append((task, base_versions[task], version))
        else:
            only_head.append(key)
    changed_tasks = {c[0] for c in changed}
    only_base = [k for k in paired.only_b if _split(k)[0] not in changed_tasks]
    return Comparison(
        paired,
        sorted(changed),
        only_head,
        only_base,
        head_scores,
        base_scores,
        head_variant,
        base_variant,
        _tokens_by_task(head_records),
        _tokens_by_task(base_records),
    )


def _points(value: float) -> str:
    return f"{value * 100:+.1f}"


def _verdict(result: Comparison) -> str:
    p = result.paired
    n = len(p.matched)
    if n < 2 or math.isnan(p.se):
        return "not detectable: fewer than 2 paired tasks"
    low, high = p.ci
    if low <= 0 <= high:
        return "no detectable difference: the 95% interval crosses 0"
    if n <= SMALL_SUITE and abs(p.mean) < MIN_DETECTABLE:
        return f"not detectable: under 20 points with {n} tasks the suite cannot tell it from noise"
    direction = "above" if p.mean > 0 else "below"
    return f"detectable: head is {abs(p.mean) * 100:.1f} points {direction} base"


def _token_lines(result: Comparison) -> list[str]:
    """The paired difference in counted tokens per trial, over the tasks both runs spent tokens on."""
    both = [k for k in result.paired.matched if k in result.head_tokens and k in result.base_tokens]
    if not both:
        return []
    base = sum(result.base_tokens[k] for k in both) / len(both)
    head = sum(result.head_tokens[k] for k in both) / len(both)
    return [
        f"counted tokens per trial: base {base:.0f}, head {head:.0f},"
        f" difference {head - base:+.0f} ({len(both)} paired tasks)"
    ]


def render(result: Comparison) -> str:
    """The paired table, the verdict and the tasks left out."""
    p = result.paired
    out = ["| task | base | head | diff (points) |", "| --- | --- | --- | --- |"]
    for key in p.matched:
        b, h = result.base_scores[key], result.head_scores[key]
        diff = sum(h) / len(h) - sum(b) / len(b)
        out.append(f"| {key} | {int(sum(b))}/{len(b)} | {int(sum(h))}/{len(h)} | {_points(diff)} |")
    if p.matched:
        stats = f"{len(p.matched)} paired tasks: difference {_points(p.mean)} points"
        if not math.isnan(p.se):
            lo, hi = p.ci
            stats += f", SE {p.se * 100:.1f}, 95% [{_points(lo)}, {_points(hi)}]"
            if not math.isnan(p.correlation):
                stats += f", correlation {p.correlation:.2f}"
        out += ["", stats]
    facts = _token_lines(result)
    if result.head_variant != result.base_variant:
        facts.insert(0, f"variants: base {result.base_variant}, head {result.head_variant}")
    out += ["", *facts, f"verdict: {_verdict(result)}"]
    for task, was, now in result.version_changed:
        out.append(f"left out: {task}: version {was} -> {now}")
    for key in result.only_head:
        out.append(f"left out: {key} only in head")
    for key in result.only_base:
        out.append(f"left out: {key} only in base")
    return "\n".join(out) + "\n"
