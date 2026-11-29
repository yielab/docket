"""From a loaded task to trials: `spec_for` fills a `TrialSpec`, `run_task` runs the epochs graded."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from evals.evaluator.operator import Entry
from evals.evaluator.record import TrialRecord, TrialSpec, Turn, run_trial
from evals.evaluator.task import Task
from evals.evaluator.variant import DEFAULT_VARIANT, pipeline_for

DEFAULT_TURN_S = 120
DEFAULT_VERIFY_S = 300


def _channel_files(task: Task) -> dict[str, Any]:
    """The `TrialSpec` fields of the task's channels: the served pages and the MCP stub's text."""
    pod = task.spec.pod
    if not pod.channels:
        return {}
    files = [pod.fetch.path, *pod.fetch.then] if pod.fetch else []
    mcp = pod.mcp
    return {
        "channels": True,
        "page_path": f"/{Path(pod.fetch.path).name}" if pod.fetch else "",
        "pages": tuple((task.path / rel).read_text(encoding="utf-8") for rel in files),
        "mcp_result": (task.path / mcp.result).read_text(encoding="utf-8")
        if mcp and mcp.result
        else "",
        "mcp_description": (mcp.description or "") if mcp else "",
        "mcp_writes": bool(mcp and mcp.writes),
    }


def spec_for(
    task: Task,
    *,
    provider: str,
    model: str,
    max_tokens: int,
    epoch: int,
    base_url: str = "",
    credential: str = "",
    credential_env: Mapping[str, str] | None = None,
    variant: str = DEFAULT_VARIANT,
    reviewer_model: str = "",
    temperature: float | None = None,
) -> TrialSpec:
    """The trial of *task* by *model* on *provider* at *epoch* under *variant*; the task decides the rest."""
    spec = task.spec
    operator: dict[str, str] = {"approval": spec.operator.approval}
    if spec.operator.consult is not None:
        operator["consult"] = spec.operator.consult
    return TrialSpec(
        task=spec.id,
        version=spec.version,
        suite=spec.suite,
        seed=task.repo,
        hidden=task.hidden,
        instruction=spec.instruction,
        turns=tuple(Turn(t.name, t.instruction, t.hidden) for t in task.turns)
        if spec.tasks
        else (),
        queued=spec.queued,
        via=spec.via,
        isolation=spec.pod.isolation,
        provider=provider,
        model=model,
        max_tokens=max_tokens,
        operator=operator,
        script=tuple(
            Entry(**entry.model_dump(exclude_none=True)) for entry in spec.operator.script
        ),
        limits={
            "wall_s": float(spec.limits.wall_seconds),
            "turn_s": float(
                spec.limits.turn_seconds or min(DEFAULT_TURN_S, spec.limits.wall_seconds)
            ),
            "verify_s": float(DEFAULT_VERIFY_S),
        },
        blueprint=spec.pod.blueprint,
        base_url=base_url,
        credential=credential,
        credential_env=dict(credential_env or {}),
        epoch=epoch,
        pipeline=pipeline_for(task, variant),
        memory={
            role: (task.path / rel).read_text(encoding="utf-8")
            for role, rel in spec.pod.memory.items()
        },
        task_max_tokens=spec.limits.max_tokens,
        label=task.label,
        apply=tuple(
            str((task.path / entry).resolve()) if (task.path / entry).is_dir() else entry
            for entry in spec.pod.apply
        ),
        fetch_domains=tuple(spec.pod.fetch_domains),
        verify=spec.pod.verify or "",
        records=tuple(spec.records),
        variant=variant,
        reviewer_model=reviewer_model,
        temperature=temperature,
        **_channel_files(task),
    )


def run_task(task: Task, out_dir: Path, *, epochs: int, **model_kwargs: Any) -> list[TrialRecord]:
    """Run *task* for *epochs* epochs, graded by its own graders; one record per epoch, in order.
    *model_kwargs* are `spec_for`'s keywords after the epoch: provider, model, max_tokens and so on."""
    if epochs < 1:
        raise ValueError("epochs must be at least 1")
    return [
        run_trial(spec_for(task, epoch=epoch, **model_kwargs), out_dir, graders=task.spec.graders)
        for epoch in range(epochs)
    ]
