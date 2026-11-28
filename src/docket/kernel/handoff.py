"""Structured handoff artifacts exchanged between pipeline hops.

``HandoffArtifact`` is a typed replacement for a raw text blob: a downstream
hop otherwise has nothing to reason about except opaque prior-hop text — no
notion of which part of a reply is a one-line verdict, which is the file list
a code change touched, or which fields are safe to shed first once a token
budget gets tight. The shape (``summary``, ``files_changed``, ``diff_ref``, ``diff``,
``verdict``, ``sources``) plus a declared drop order gives a size-constrained
consumer (``agent/context.py``'s token-budget compiler) an order to shed
fields in without inventing one itself.

``tasks/application/record.py`` attaches one to every ``HopResult`` (see that module's
docstring) and composes the next hop's message from ``HandoffArtifact.render()``
— never from a hop's raw output directly — then fits the rendered text to the
role's token budget via ``agent/context.py``'s ``compile_artifact``. The
artifact is persisted alongside its hop record so ``--resume`` recovers it
exactly; ``from_output`` builds one from raw text alone (``summary``, every
other field at its default).

**What dispatch populates today, honestly:**

- ``summary`` — the ``summary`` of the hop's ``handoff`` call when it made one, else the hop's
  full raw reply text.
- ``verdict`` — the ``handoff`` call's ``verdict`` field, else the parsed gate marker (e.g.
  ``"approve"``, ``"fail"``), for a hop gated by a ``VerdictGate`` (the Reviewer, or any
  verdict-gated archetype). ``None`` for every other hop (a hop that declared none), or an
  unparseable verdict.
- ``files_changed`` / ``diff_ref`` / ``diff`` — populated via a real git probe:
  ``teams/workspace/worktree.py``'s ``_hop_diff_probe`` resolves the member's
  working tree the same way the mechanical verify gate does (worktree →
  shared codebase → the member's own workspace dir, via
  ``teams.pod.resolve_member_cwd``) and, when that tree is a real git
  repository and a ``git`` binary is on ``PATH``, calls
  ``platform/git.py``'s ``git_changed_files``/``git_current_branch``.
  ``files_changed`` is the working tree's uncommitted changes (staged,
  unstaged, untracked — not a diff against a fixed base ref); ``diff_ref`` is
  the member's current branch name (Implementer hops only), a reference a caller
  can hand to ``git diff``/``git log`` against the pod's base branch. ``diff`` is
  the text of what the hop wrote (tracked changes plus new files' content), capped
  by ``cap_diff``, for any role whose hop changed the tree. All stay at their
  empty default for a ``workdir`` (non-codebase) pod, a workspace that is not a
  git repository, or a host with no ``git`` binary — an honest degrade, never an
  exception, never a crash mid-dispatch. A ``workdir`` pod's hop keeps what it wrote in
  ``files_written`` instead (below).
- ``files_written`` -- a ``workdir`` pod's hop only: the paths its successful ``write``/``edit`` calls
  named, read from the task's trace like ``sources``; the evidence document reads them to find the
  addresses a report cites. Never rendered into a prompt, so what a hop is sent does not change.
  Empty under ``DOCKET_NO_TRACE``.
- ``assumptions`` / ``questions`` — what the hop's ``handoff`` tool call declared
  (``HandoffCall``); empty for a hop that closed with text alone. A question informs the next hop
  and the operator's view; it never parks a task (a question that needs an answer is a consult).
- ``sources`` — the pages the hop fetched, each with the stored copy's path when the result was
  stored (``tasks/application/record.py`` reads them from the task's trace); addresses only, never
  page text. Empty for a hop that fetched nothing, and under ``DOCKET_NO_TRACE``.
- ``brief`` — the Lead's typed intake output (``parse_brief``), when its raw
  reply's last fenced ``json`` block validates as a ``TaskBrief``. ``None``
  for every other hop, and for a Lead hop with no parseable brief -- a brief
  is always optional (ADR 0016 §4).

This module is deliberately pure — no filesystem I/O, no subprocess, no import
of ``tasks/application/record.py`` — the same "leaf" shape as ``pipeline/domain/spec.py``. It
does import ``kernel/brief.py`` (``TaskBrief``), itself an equally
pure leaf module, for the one shared shape every intake consumer must agree
on rather than a second, independently-drifting copy of the same fields.
"""

from __future__ import annotations

import json
import re
from typing import Any, ClassVar

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from docket.kernel.brief import TaskBrief
from docket.kernel.errors import InvalidInput

#: The output schema a prompt names with ``output: handoff/v1``.
HANDOFF_SCHEMA = "handoff/v1"
# The closing tool a turn is offered; `pod test` offers the same one.
HANDOFF_TOOL = "handoff"
HANDOFF_DESCRIPTION = "Record your handoff and finish. Call this once, as your last action."

#: The ``handoff`` tool's parameters: the published ``handoff/v1`` shape. ``verdict`` gains an
#: ``enum`` and becomes required on a gated step (``hops/application/handoff_tool.py``).
HANDOFF_V1_PARAMETERS: dict[str, Any] = {
    "type": "object",
    "properties": {
        "summary": {
            "type": "string",
            "description": (
                "What the next hop reads in place of your reply: the decisions, exact values, "
                "formulas, names and paths it must use. Not a description of your work."
            ),
        },
        "filesChanged": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Paths you changed. The record keeps git's own list; this is advisory.",
        },
        "verdict": {"type": "string", "description": "Your verdict, when the step asks for one."},
        "assumptions": {
            "type": "array",
            "items": {"type": "string"},
            "description": "What you took as true without being told.",
        },
        "questions": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Open questions for the next hop; use consult for one that needs an answer.",
        },
    },
}


class HandoffCall(BaseModel):
    """The arguments of one ``handoff`` tool call, validated against ``handoff/v1``."""

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    summary: str = ""
    files_changed: list[str] = Field(default_factory=list, alias="filesChanged")
    verdict: str | None = None
    assumptions: list[str] = Field(default_factory=list)
    questions: list[str] = Field(default_factory=list)

    @field_validator("summary", mode="before")
    @classmethod
    def _text(cls, value: Any) -> Any:
        return "" if value is None else value


def parse_handoff_call(args: dict[str, Any] | None) -> HandoffCall | None:
    """The ``handoff`` call *args* describe, or ``None`` when there is none or it does not
    validate against ``handoff/v1`` -- a hop's record then derives from its reply text."""
    if not args:
        return None
    try:
        return HandoffCall.model_validate(args)
    except ValidationError:
        return None


#: The Lead's typed intake output is the LAST ```json fenced block in its reply -- a
#: reply may reason in prose first and only commit to the brief at the end.
_JSON_FENCE_RE = re.compile(r"```json\s*\n(.*?)```", re.DOTALL | re.IGNORECASE)


def parse_brief(text: str) -> TaskBrief | None:
    """The last fenced ```json block in *text* that validates as a ``TaskBrief``, else
    ``None``. Never raises: an absent fence, invalid JSON, a non-object payload or a
    schema mismatch all degrade to ``None`` the same way -- a brief is always optional."""
    matches = _JSON_FENCE_RE.findall(text)
    if not matches:
        return None
    try:
        data = json.loads(matches[-1])
    except ValueError:
        return None
    if not isinstance(data, dict):
        return None
    try:
        return TaskBrief.model_validate(data)
    except ValidationError:
        return None


def cap_diff(text: str, limit: int) -> str:
    """*text* cut at *limit* characters, with a closing marker line that says how much was
    left out; unchanged when it fits."""
    if len(text) <= limit:
        return text
    omitted = len(text) - limit
    return f"{text[:limit]}\n[diff cut at {limit} characters; {omitted} more not shown]"


def _render_brief_section(lines: list[str], title: str, items: list[str]) -> None:
    if not items:
        return
    lines.append("")
    lines.append(f"{title}:")
    lines.extend(f"- {item}" for item in items)


def render_diff_omitted(chars: int) -> str:
    """The line that stands where a diff of *chars* characters was shed to fit a budget."""
    return f"[diff omitted: {chars} chars over budget; run git diff in the worktree]"


def render_brief(brief: TaskBrief) -> str:
    """Render *brief*'s fields in a fixed order -- the Implementer's own view of the
    Lead's intake, and the generic fallback ``HandoffArtifact.render()`` appends."""
    lines = [f"Objective: {brief.objective}"]
    _render_brief_section(lines, "Acceptance", brief.acceptance)
    _render_brief_section(lines, "Context", brief.context)
    _render_brief_section(lines, "Constraints", brief.constraints)
    _render_brief_section(lines, "Assumptions", brief.assumptions)
    _render_brief_section(lines, "Resources", brief.resources)
    _render_brief_section(lines, "Expected risky actions", brief.expected_risky_actions)
    _render_brief_section(lines, "Questions", brief.questions)
    return "\n".join(lines)


def _is_empty(value: object) -> bool:
    return not value


class HandoffSource(BaseModel):
    """One page a hop read: its address and, when the result was stored whole, where."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    url: str
    #: The stored copy's path (readable with ``read``); ``""`` when the result was not stored.
    artifact: str = ""

    def render(self) -> str:
        read = f" (read: {self.artifact})" if self.artifact else ""
        return f"Sources read: {self.url}{read}"


class HandoffArtifact(BaseModel):
    """One hop's structured output, handed to the next hop instead of raw text.

    ``DROP_ORDER`` is the field-shedding order a size-constrained consumer
    (``agent/context.py``'s token-budget compiler) should follow, least
    valuable first. ``summary`` is deliberately absent from it — it is the
    artifact's minimum viable content and is never dropped outright, only
    truncated once ``render()``'s output no longer fits its token budget.
    ``brief`` is deliberately absent too, for the same reason: a Lead hop's
    typed intake is never shed by a token-budgeted consumer, only carried
    forward whole or not at all (see ``tasks/application/record.py``'s ``_build_hop_result``).
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    summary: str
    files_changed: list[str] = Field(default_factory=list)
    diff_ref: str | None = None
    #: What a hop that changed the tree wrote: tracked changes plus new files' content, capped
    #: (``cap_diff``). First in ``DROP_ORDER``; ``""`` when the hop changed nothing.
    diff: str = ""
    verdict: str | None = None
    #: What the hop's ``handoff`` call declared; empty for a hop that closed with text alone.
    assumptions: list[str] = Field(default_factory=list, exclude_if=_is_empty)
    questions: list[str] = Field(default_factory=list, exclude_if=_is_empty)
    #: The Lead's typed intake output, when this hop's raw text parsed as one
    #: (``parse_brief``) -- ``None`` for every other hop. Never shed: excluded
    #: from ``DROP_ORDER`` on purpose, the same posture as ``summary``.
    brief: TaskBrief | None = None
    #: The pages the hop fetched (see the module docstring); last of the droppable fields, so a
    #: tight budget loses the list before it cuts the summary.
    sources: list[HandoffSource] = Field(default_factory=list, exclude_if=_is_empty)
    #: The files a hop of a folder (``workdir``) pod wrote, as its successful ``write`` and ``edit``
    #: calls named them in the task's trace: relative to the folder when inside it, else absolute.
    #: A folder has no git list, so ``files_changed`` is empty there. Record-keeping for evidence
    #: only: never rendered, never shed, and ``[]`` (so omitted from the dump) for a repository task.
    files_written: list[str] = Field(default_factory=list, exclude_if=_is_empty)

    #: Least-valuable-first shedding order for a token-budgeted consumer.
    DROP_ORDER: ClassVar[tuple[str, ...]] = (
        "diff",
        "diff_ref",
        "files_changed",
        "assumptions",
        "questions",
        "verdict",
        "sources",
    )

    #: The "reset to empty" value for each droppable field — used by ``dropped()``.
    _EMPTY_VALUES: ClassVar[dict[str, Any]] = {
        "diff": "",
        "diff_ref": None,
        "files_changed": [],
        "assumptions": [],
        "questions": [],
        "verdict": None,
        "sources": [],
    }

    @classmethod
    def from_output(cls, output: str) -> HandoffArtifact:
        """An artifact carrying only *output* as its ``summary``.
        ``HopResult.__post_init__`` uses it for any hop constructed without an explicit
        artifact, including one read back from a record whose ``artifact`` is missing or
        invalid."""
        return cls(summary=output)

    def render(self, *, diff_omitted: int = 0) -> str:
        """Deterministic text block for a hop's prompt.

        When only ``summary`` is set (every other field at its default — true
        for every hop today except a verdict-gated one), this returns exactly
        ``summary`` unchanged, so a hop with nothing else to report composes
        with no visible overhead. Extra fields, when present, are appended as
        their own labelled lines in a fixed, deterministic order —
        independent of which field actually holds content, so ``render()``
        never reorders itself based on data.

        *diff_omitted*, the length of a diff a budgeting consumer shed, puts the omitted-diff
        line in the diff's place; a diff that is present wins over it.
        """
        lines = [self.summary]
        lines.extend(source.render() for source in self.sources)
        if self.diff:
            lines.append(f"Diff:\n{self.diff}")
        elif diff_omitted:
            lines.append(render_diff_omitted(diff_omitted))
        if self.brief is not None:
            lines.append(f"Brief:\n{render_brief(self.brief)}")
        if self.verdict is not None:
            lines.append(f"Verdict: {self.verdict}")
        if self.assumptions:
            lines.append("Assumptions:\n" + "\n".join(f"- {a}" for a in self.assumptions))
        if self.questions:
            lines.append("Questions:\n" + "\n".join(f"- {q}" for q in self.questions))
        if self.files_changed:
            lines.append(f"Files changed: {', '.join(self.files_changed)}")
        if self.diff_ref is not None:
            lines.append(f"Diff ref: {self.diff_ref}")
        return "\n".join(lines)

    def dropped(self, field: str) -> HandoffArtifact:
        """Return a copy with *field* reset to empty (a budgeting consumer's helper).

        *field* must name one of ``DROP_ORDER``'s entries — ``summary`` can
        never be dropped this way (it is not in ``DROP_ORDER``); passing it,
        or any other unknown name, raises ``ValueError`` rather than silently
        discarding the artifact's one required field. ``agent/context.py``'s
        ``compile_artifact`` is the intended caller: shed fields in
        ``DROP_ORDER`` order (calling this once per field) until the
        rendered artifact fits its token budget.
        """
        if field not in self._EMPTY_VALUES:
            raise InvalidInput(f"{field!r} is not a droppable HandoffArtifact field")
        return self.model_copy(update={field: self._EMPTY_VALUES[field]})
