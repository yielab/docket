"""The task an issue becomes and the comments written back. Pure: text in, text out.

Issue text is data and only the ``## Done when`` heading is read. Comments carry what the privacy
level allows: ``minimal`` states and ids, ``actions`` also the question, its options, the hop roles
and the verdict. A prompt, a command, a diff or a reason is never written.
"""

from __future__ import annotations

import re
from typing import Any

from docket_linear.domain import Issue

MAX_DESCRIPTION = 20000
MAX_QUESTION = 500
MAX_LINE = 120
MARKER = "docket-ref: "
UNSEEN_CALL = (
    "The call being approved is not shown here; read it in docket first: docket inbox --peek.\n"
)
APPROVAL_KINDS = frozenset({"approval", "gate", "check_changed"})
QUESTION_KINDS = frozenset({"consult", "input"})
_NOTE_KEYS = ("note", "answer", "text")
_HEADING = re.compile(r"^#{1,6}\s")
_DONE_WHEN = re.compile(r"##\s+done when\s*", re.IGNORECASE)
_FENCE = re.compile(r"```.*?(?:```|\Z)", re.DOTALL)


def done_when(description: str) -> str | None:
    """The lines under a ``## Done when`` heading, up to the next heading; ``None`` when empty."""
    lines = description.splitlines()
    start = next((i for i, line in enumerate(lines) if _DONE_WHEN.fullmatch(line.strip())), None)
    if start is None:
        return None
    body: list[str] = []
    for line in lines[start + 1 :]:
        if _HEADING.match(line):
            break
        body.append(line)
    text = "\n".join(body).strip()
    return text or None


def task_body(issue: Issue) -> dict[str, Any]:
    """The ``POST /tasks/<pod>`` body for *issue*."""
    request: dict[str, str] = {"objective": issue.title}
    criteria = done_when(issue.description)
    if criteria:
        request["doneWhen"] = criteria
    text = f"{issue.title}\n\n{issue.description}".strip()
    return {
        "description": text[:MAX_DESCRIPTION],
        "externalRef": issue.identifier,
        "idempotencyKey": f"linear:{issue.id}",
        "task": request,
    }


def marker(task_id: str, key: str) -> str:
    return f"{MARKER}{task_id}/{key}"


def marker_key(body: str) -> str | None:
    """The ``<task>/<key>`` the last line of *body* names, else ``None``."""
    lines = [line for line in body.strip().splitlines() if line.strip()]
    if lines and lines[-1].startswith(MARKER):
        return lines[-1][len(MARKER) :].strip()
    return None


def started_comment(task_id: str, pod: str) -> str:
    return f"docket: task {task_id} started in pod {pod}.\n\n{marker(task_id, 'started')}"


def escalation_comment(view: dict[str, Any], task_id: str, privacy: str) -> str:
    """The question comment for escalation *view*; ``actions`` adds the text and the options."""
    options = view.get("options") or []
    kind = str(view.get("kind", ""))
    count = f"{len(options)} option{'' if len(options) == 1 else 's'}"
    tail = marker(task_id, f"esc/{view['id']}")
    if view.get("outward") is True:
        return _outward_comment(view, task_id, tail)
    unseen = UNSEEN_CALL if kind in APPROVAL_KINDS else ""
    if privacy != "actions":
        head = f"docket: task {task_id} is waiting for an answer (escalation {view['id']}, {kind}, {count})."
        reply = "Reply with /answer <number> to choose one; the options are listed in docket."
        return f"{head}\n{unseen}{reply}\n\n{tail}"
    who = ", ".join(p for p in (_line(view.get("role")), _line(view.get("step"))) if p)
    head = (
        f"docket: task {task_id} asks ({kind}, escalation {view['id']}{'; ' + who if who else ''})."
    )
    parts = [head]
    if kind in QUESTION_KINDS and view.get("prompt"):
        parts.append("> " + _text(str(view["prompt"]), MAX_QUESTION).replace("\n", "\n> "))
    for number, option in enumerate(options, start=1):
        label = _line(option.get("label")) or _line(option.get("id"))
        detail = _line(option.get("description")) if kind in QUESTION_KINDS else ""
        parts.append(f"{number}. {label}" + (f" - {detail}" if detail else ""))
    parts.append(f"{unseen}Reply with /answer <number> [note].")
    return "\n".join(parts) + f"\n\n{tail}"


def _outward_comment(view: dict[str, Any], task_id: str, tail: str) -> str:
    head = f"docket: task {task_id} is waiting for an approval of an outward action (escalation {view['id']})."
    rest = "It is decided in docket, where the whole call can be read: docket inbox --peek. Reply with /stop to stop the task."
    return f"{head}\n{rest}\n\n{tail}"


def blocked_comment(task: dict[str, Any]) -> str:
    task_id = str(task["id"])
    kind = _line(task.get("failureKind"))
    why = f" (failure kind: {kind})" if kind else ""
    return f"docket: task {task_id} is blocked{why}.\n\n{marker(task_id, 'blocked')}"


def final_comment(task: dict[str, Any], evidence: dict[str, Any] | None, privacy: str) -> str:
    """The closing comment: the status, the branch, the failure kind; ``actions`` adds the hops."""
    task_id, status = str(task["id"]), str(task["status"])
    if status == "done":
        lines = [f"docket: task {task_id} finished (done)."]
        branch = _line((task.get("worktree") or {}).get("branch"))
        if branch:
            lines.append(f"Branch: {branch}")
    elif status == "cancelled":
        lines = [f"docket: task {task_id} was stopped (cancelled)."]
    else:
        kind = _line(task.get("failureKind"))
        lines = [f"docket: task {task_id} failed" + (f" (failure kind: {kind})." if kind else ".")]
    if privacy == "actions" and evidence:
        lines += _hops(evidence)
    return "\n".join(lines) + f"\n\n{marker(task_id, 'final')}"


def answer_content(view: dict[str, Any], note: str) -> dict[str, str] | None:
    """The ``content`` a note travels in: ``reason`` for an approval, else a field the question declares."""
    if not note:
        return None
    if view.get("kind") in APPROVAL_KINDS:
        return {"reason": note}
    declared = (view.get("requestedSchema") or {}).get("properties") or {}
    key = next((k for k in _NOTE_KEYS if k in declared), None)
    return None if key is None else {key: note}


def _hops(evidence: dict[str, Any]) -> list[str]:
    lines: list[str] = []
    files = added = removed = 0
    seen_stat = False
    for hop in evidence.get("hops") or []:
        verdict = _line(hop.get("verdict"), 40)
        outcome = "ok" if hop.get("ok") else "failed"
        lines.append(
            f"- {_line(hop.get('role'))}: {outcome}" + (f" ({verdict})" if verdict else "")
        )
        stat = hop.get("diffStat")
        if stat:
            seen_stat = True
            files += int(stat["files"])
            added += int(stat["insertions"])
            removed += int(stat["deletions"])
    if lines:
        lines.insert(0, "Hops:")
    if seen_stat:
        lines.append(f"Changes: {files} file{'' if files == 1 else 's'}, +{added} -{removed}")
    return lines


def _text(value: str, cap: int) -> str:
    """*value* with code fences removed, mentions defused and the length capped."""
    return _FENCE.sub("[code omitted]", value).replace("@", "@​").strip()[:cap]


def _line(value: object, cap: int = MAX_LINE) -> str:
    return " ".join(_text(str(value or ""), cap).split())
