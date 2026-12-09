"""evidence: what a finished task's hops kept, as one published model (1.1.0).

``task_evidence`` is the one builder. It reads the persisted task record and projects each hop
through these models; later surfaces (CLI, HTTP) serve the result and never assemble it
themselves. Everything here is measured or recorded: tokens are the endpoint's counts, never an
estimate or a dollar figure, and the model carries no score or verdict about the evidence.
"""

from __future__ import annotations

import codecs
import re
from pathlib import Path
from typing import Any, Literal, cast

from pydantic import BaseModel, ConfigDict, Field, SerializerFunctionWrapHandler, model_serializer

from docket.kernel.errors import InvalidInput, NotFound
from docket.tasks.application import record as _record
from docket.tasks.application.repository import TaskRepository
from docket.tasks.domain.task import HopResult, TaskRecord

EVIDENCE_V1_1: Literal["1.1.0"] = "1.1.0"
EvidenceVersion = Literal["1.1.0"]

#: The most of one written file read for the addresses it cites; the rest is not looked at.
CITATION_READ_MAX_BYTES = 1_048_576
_ADDRESS = re.compile(r"https?://[^\s<>\"'`]+")
#: What prose puts after an address and the address does not own.
_TRAILING_PUNCTUATION = ".,)]>"


class EvidenceNotFound(NotFound):
    """No task with this id exists in the pod's queue."""


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)


class VerifyEvidence(_Model):
    cmd: str
    exit_code: int = Field(alias="exitCode")
    duration_s: float = Field(alias="durationS")
    output_tail: str = Field(alias="outputTail")


class DiffStat(_Model):
    files: int
    insertions: int
    deletions: int


class UsageEvidence(_Model):
    input: int
    output: int


class TraceLink(_Model):
    """``session`` is the identifier ``docket task trace <ref>`` and the trace reader accept;
    ``project`` is the identifier ``GET /traces/<project>`` accepts. ``firstTs``/``lastTs`` are
    the second-resolution window of this hop's events within that session's file."""

    project: str
    session: str
    first_ts: str = Field(alias="firstTs")
    last_ts: str = Field(alias="lastTs")


class HopEvidence(_Model):
    role: str
    step_id: str = Field(alias="stepId")
    ok: bool
    verdict: str | None = None
    verify: VerifyEvidence | None = None
    commit: str | None = None
    base_commit: str | None = Field(None, alias="baseCommit")
    diff_stat: DiffStat | None = Field(None, alias="diffStat")
    usage: UsageEvidence | None = None
    trace: TraceLink | None = None


class SourceEvidence(_Model):
    """An address a hop of the task read; ``stored`` says a copy of the page was kept."""

    url: str
    stored: bool


class TaskEvidence(_Model):
    """The shared shape; ``TaskEvidence11`` is the only published document and pins ``v``."""

    v: str
    pod: str
    task_id: str = Field(alias="taskId")
    status: str
    hops: list[HopEvidence]
    sources: list[SourceEvidence] | None = None
    unread_citations: list[str] | None = Field(None, alias="unreadCitations")


class GateEvidence(_Model):
    """The label and raw exit of an external gate; no verdict about the work is added."""

    label: str
    exit_code: int = Field(alias="exitCode")
    reasons_invalid: bool = Field(alias="reasonsInvalid")


class DirectiveEvidence(_Model):
    path: str
    sha256: str


class HopEvidence11(HopEvidence):
    """``gate`` is absent, never ``null``, on a hop that ran no external gate."""

    gate: GateEvidence | None = None

    @model_serializer(mode="wrap")
    def _omit_absent(self, handler: SerializerFunctionWrapHandler) -> dict[str, Any]:
        data = cast("dict[str, Any]", handler(self))
        if self.gate is None:
            data.pop("gate", None)
        return data


class TaskEvidence11(TaskEvidence):
    """``directives`` is absent, never ``null``, when no hop composed a repository file.
    ``sources`` and ``unreadCitations`` are a folder task's only, and likewise absent when empty."""

    v: Literal["1.1.0"] = EVIDENCE_V1_1
    hops: list[HopEvidence11]  # type: ignore[assignment]
    directives: list[DirectiveEvidence] | None = None

    @model_serializer(mode="wrap")
    def _omit_absent(self, handler: SerializerFunctionWrapHandler) -> dict[str, Any]:
        data = cast("dict[str, Any]", handler(self))
        for key, value in (
            ("directives", self.directives),
            ("sources", self.sources),
            ("unreadCitations", self.unread_citations),
        ):
            if value is None:
                data.pop(key, None)
        return data


def _hop_evidence(hop: HopResult) -> HopEvidence:
    """One stored hop -> ``HopEvidence``. Every optional block degrades to ``None`` when absent or
    malformed, so a record written before these fields existed still builds."""
    verify: VerifyEvidence | None = None
    if hop.verify is not None:
        try:
            verify = VerifyEvidence.model_validate(
                {k: hop.verify[k] for k in ("cmd", "exitCode", "durationS", "outputTail")}
            )
        except (KeyError, ValueError):
            verify = None

    git = hop.evidence or {}
    diff_stat: DiffStat | None = None
    if git.get("diffStat") is not None:
        try:
            diff_stat = DiffStat.model_validate(git["diffStat"])
        except ValueError:
            diff_stat = None

    usage: UsageEvidence | None = None
    if hop.usage is not None:
        try:
            usage = UsageEvidence.model_validate(
                {key: hop.usage[key] for key in ("input", "output") if key in hop.usage}
            )
        except ValueError:
            usage = None

    trace: TraceLink | None = None
    if hop.trace is not None:
        try:
            trace = TraceLink.model_validate(hop.trace)
        except ValueError:
            trace = None

    commit, base_commit = git.get("commit"), git.get("baseCommit")
    return HopEvidence(
        role=hop.role,
        step_id=hop.step_id or hop.role,
        ok=hop.ok,
        verdict=hop.artifact.verdict if hop.artifact is not None else None,
        verify=verify,
        commit=commit if isinstance(commit, str) else None,
        base_commit=base_commit if isinstance(base_commit, str) else None,
        diff_stat=diff_stat,
        usage=usage,
        trace=trace,
    )


def _gate_evidence(hop: HopResult) -> GateEvidence | None:
    """The hop's external-gate block: only a ``verify`` that carries a ``label`` ran one."""
    verify = hop.verify
    if verify is None or not isinstance(verify.get("label"), str):
        return None
    try:
        return GateEvidence.model_validate(
            {
                "label": verify["label"],
                "exitCode": verify["exitCode"],
                "reasonsInvalid": bool(verify.get("reasonsInvalid", False)),
            }
        )
    except (KeyError, ValueError):
        return None


def _directives(hops: list[HopResult]) -> list[DirectiveEvidence]:
    """Distinct ``(path, sha256)`` pairs the hops recorded, in first-seen order."""
    seen: dict[tuple[str, str], None] = {}
    for hop in hops:
        for path, digest in hop.repo_files.items():
            seen.setdefault((path, digest))
    return [DirectiveEvidence(path=p, sha256=d) for p, d in seen]


def _written_text(folder: str, named: str) -> str:
    """The first ``CITATION_READ_MAX_BYTES`` of the file a hop wrote, ``""`` when it is gone, is not
    a regular file or UTF-8 text, or (a relative path) resolves outside *folder*."""
    root = Path(folder).resolve()
    given = Path(named)
    path = (given if given.is_absolute() else root / given).resolve()
    if not given.is_absolute() and not path.is_relative_to(root):
        return ""
    try:
        if not path.is_file():
            return ""
        with path.open("rb") as handle:
            data = handle.read(CITATION_READ_MAX_BYTES)
        cut = len(data) == CITATION_READ_MAX_BYTES
        return codecs.getincrementaldecoder("utf-8")().decode(data, final=not cut)
    except (OSError, UnicodeDecodeError):
        return ""


def _folder_sources(project: str, task: TaskRecord) -> tuple[list[SourceEvidence], list[str]]:
    """``(sources, unreadCitations)`` of a folder task: every address a hop read once, first read
    first, and every ``http``/``https`` address in the files the hops wrote that no hop read, in
    first-found order. A code task has neither."""
    folder = _record.task_folder(project, task)
    if not folder:
        return [], []
    stored: dict[str, bool] = {}
    written: dict[str, None] = {}
    for hop in task.hops:
        for source in hop.artifact.sources if hop.artifact is not None else ():
            stored[source.url] = stored.get(source.url, False) or bool(source.artifact)
        for named in hop.artifact.files_written if hop.artifact is not None else ():
            written.setdefault(named)
    unread: dict[str, None] = {}
    for named in written:
        for found in _ADDRESS.finditer(_written_text(folder, named)):
            address = found.group().rstrip(_TRAILING_PUNCTUATION)
            if address.split("//", 1)[1] and address not in stored:
                unread.setdefault(address)
    return [SourceEvidence(url=u, stored=ok) for u, ok in stored.items()], list(unread)


def task_evidence(project: str, task_id: str, version: EvidenceVersion) -> TaskEvidence:
    """The one evidence builder: *task_id*'s record in pod *project* as the *version* document.
    Raises ``EvidenceNotFound`` for an unknown task and ``ValueError`` for an unknown version."""
    if version != EVIDENCE_V1_1:
        raise InvalidInput(f"unknown evidence version {version!r}")
    task = TaskRepository.for_pod(project).get(task_id)
    if task is not None:
        sources, unread = _folder_sources(project, task)
        return TaskEvidence11(
            pod=project,
            task_id=task_id,
            status=task.status.value,
            hops=[
                HopEvidence11(**dict(_hop_evidence(hop)), gate=_gate_evidence(hop))
                for hop in task.hops
            ],
            directives=_directives(task.hops) or None,
            sources=sources or None,
            unread_citations=unread or None,
        )
    raise EvidenceNotFound(f"no task {task_id!r} in pod {project!r}")
