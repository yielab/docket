"""The team a suite runs under: `team` (today's), `team-cross` (the Reviewer on a second model) and
`solo-gate` (one Implementer step gated by the task's public check). The rules are
specs/test-framework.md "Team variants".

Pure: a task and a variant name in, the pipeline text the pod is given out. The world applies it.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

import yaml  # type: ignore[import-untyped]

from evals.evaluator.task import BUILD, Task

VARIANTS = ("solo-gate", "team", "team-cross")
DEFAULT_VARIANT = "team"
SOLO_NAME = "solo-gate"
IMPLEMENTER = "implementer"


class VariantError(ValueError):
    """The variant flags, or a task, cannot make the team the run asked for."""


def variant_of(record: Mapping[str, Any]) -> str:
    """The variant a record names; a record written before variants existed ran the default team."""
    return str(record.get("variant", DEFAULT_VARIANT))


def _implementer_step(pipeline: str) -> Mapping[str, Any] | None:
    """The first top-level step of *pipeline* that runs the Implementer, as the author wrote it."""
    steps = (yaml.safe_load(pipeline) or {}).get("steps", [])
    return next(
        (s for s in steps if isinstance(s, Mapping) and IMPLEMENTER in s.values()),
        None,
    )


def _names_a_command(verify: Any) -> bool:
    """Whether a step's `verify:` value carries its own command, in either authored form."""
    command = verify.get("command") if isinstance(verify, Mapping) else verify
    return isinstance(command, str) and bool(command.strip())


def _solo_gate(task: Task) -> str:
    """One Implementer step carrying the `verify:` of the task's own Implementer step, else `true`,
    which defers to the task's `pod.verify`; a task with neither command has no gate and is refused."""
    verify: Any = True
    if task.spec.pipeline is not None:
        step = _implementer_step((task.path / task.spec.pipeline).read_text(encoding="utf-8"))
        if step is None:
            raise VariantError(f"{task.id}: its pipeline has no Implementer step for solo-gate")
        verify = step.get("verify") or True
    elif task.spec.pod.blueprint != BUILD:
        raise VariantError(f"{task.id}: blueprint {task.spec.pod.blueprint!r} has no Implementer")
    if not _names_a_command(verify) and task.spec.pod.verify is None:
        raise VariantError(f"{task.id}: no public check to gate solo-gate (`pod.verify`)")
    doc = {"name": SOLO_NAME, "steps": [{"implement": IMPLEMENTER, "verify": verify}]}
    return str(yaml.safe_dump(doc, sort_keys=False))


def pipeline_for(task: Task, variant: str) -> str | None:
    """The pipeline text the trial's pod is given: the task's own (or none, the blueprint's) under
    `team` and `team-cross`, the solo step under `solo-gate`."""
    if variant == SOLO_NAME:
        return _solo_gate(task)
    if task.spec.pipeline is None:
        return None
    return (task.path / task.spec.pipeline).read_text(encoding="utf-8")


def check_variant(tasks: Sequence[Task], variant: str, reviewer_model: str) -> None:
    """Refuse before any trial a variant the flags do not make, or the tasks the variant cannot
    hold, every one of them named."""
    if variant not in VARIANTS:
        raise VariantError(f"--variant {variant!r} is not one of {', '.join(VARIANTS)}")
    if variant == "team-cross" and not reviewer_model:
        raise VariantError("--variant team-cross needs --reviewer-model")
    if variant != "team-cross" and reviewer_model:
        raise VariantError(f"--reviewer-model belongs to team-cross, not {variant}")
    refused: list[str] = []
    for task in tasks:
        try:
            pipeline_for(task, variant)
        except VariantError as error:
            refused.append(str(error))
    if refused:
        raise VariantError("; ".join(refused))
