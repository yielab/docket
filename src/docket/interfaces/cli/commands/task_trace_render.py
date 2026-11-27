"""How `docket task trace` words a trace: the steps a person follows, or every event with `--all`."""

from __future__ import annotations

import contextlib
import json
import re
import time
from collections.abc import Callable, Mapping, Sequence
from datetime import datetime
from pathlib import Path
from typing import Any

from docket.interfaces.cli.render import text, ui
from docket.kernel import text as _text
from docket.observability import trace as _trace

TAIL_POLL_S = 0.5
ARG_MAX = 80
_ROLE_WIDTH = 11

# The argument that says the most about a call, first match wins. A tool outside these shows its
# first argument's value.
_TELLING_ARGS = ("command", "url", "query", "pattern", "path", "file_path", "file")
_CALL_ARG = re.compile(r'(\w+)=("(?:[^"\\]|\\.)*"|\S+)')


def _sep() -> str:
    return " - " if ui.is_plain() else " · "


def _cut(value: str) -> str:
    return _text.ellipsize(_text.one_line(value), ARG_MAX)


def tool_target(args: Mapping[str, Any]) -> str:
    """What a tool call was about: the telling argument, else the first one's value, on one line cut
    at 80 characters; empty when the call carried none."""
    for key in _TELLING_ARGS:
        if args.get(key) not in (None, ""):
            return _cut(str(args[key]))
    first = next((v for v in args.values() if v not in (None, "")), "")
    return _cut(first if isinstance(first, str) else json.dumps(first))


def _arguments(raw: object) -> dict[str, Any]:
    if isinstance(raw, dict):
        return raw
    if isinstance(raw, str):
        with contextlib.suppress(ValueError):
            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                return parsed
    return {}


def prompt_call(prompt: str) -> str:
    """The target of the call an approval's prompt names (``call=<tool> key=<json> ...``, the
    rendering of ``render_tool_call``); empty when the prompt names none."""
    _, found, rest = prompt.rpartition("call=")
    if not found:
        return ""
    args: dict[str, Any] = {}
    for key, raw in _CALL_ARG.findall(rest.partition(" ")[2]):
        try:
            args[key] = json.loads(raw)
        except ValueError:
            args[key] = raw
    return tool_target(args)


def call_targets(records: Sequence[Mapping[str, Any]]) -> dict[str, str]:
    """Each tool call's call id mapped to what it was about, from the trace's `tool_call` events."""
    out: dict[str, str] = {}
    for r in records:
        payload = r.get("payload")
        if (
            r.get("event_type") == "tool_call"
            and isinstance(payload, dict)
            and payload.get("callId")
        ):
            out[str(payload["callId"])] = tool_target(_arguments(payload.get("arguments")))
    return out


def _moment(record: Mapping[str, Any]) -> datetime | None:
    for key in ("ts_us", "ts"):
        with contextlib.suppress(ValueError, TypeError):
            return datetime.fromisoformat(str(record.get(key)))
    return None


def _seconds(start: Mapping[str, Any], end: Mapping[str, Any]) -> float | None:
    a, b = _moment(start), _moment(end)
    return (b - a).total_seconds() if a and b else None


def event_line(r: dict[str, Any]) -> str:
    """One event as `--all` prints it: time, type, role and the payload's telling keys."""
    ts = str(r.get("ts", "?"))[:19]
    etype = str(r.get("event_type", "?"))
    role = str(r.get("agent_role", "") or "")
    payload = r.get("payload", {})
    parts: list[str] = []
    if etype == "llm_call" and isinstance(payload, dict):
        parts.append(str(payload.get("model") or ""))
        in_tok, out_tok = payload.get("inputTokens"), payload.get("outputTokens")
        if in_tok is not None or out_tok is not None:
            parts.append(f"in={in_tok or 0}/out={out_tok or 0}")
        if payload.get("ok") is False:
            parts.append(f"failed: {payload.get('failureKind') or 'unknown'}")
    elif isinstance(payload, dict):
        for k in ("tool", "hop", "status", "action", "text", "task_id", "pct"):
            if payload.get(k) is not None:
                parts.append(f"{k}={payload[k]}")
    extras = []
    if r.get("duration_ms") is not None:
        extras.append(f"{r['duration_ms']}ms")
    who = f"  ({role})" if role and role != "unknown" else ""
    summary = "  " + "  ".join(p for p in parts if p) if any(parts) else ""
    tail = f"  [{'  '.join(extras)}]" if extras else ""
    return f"  {ts}  {etype:<25}{who}{summary}{tail}"


class TraceView:
    """The steps of a trace as lines: `feed` each record in file order, then `flush`. A tool call
    prints when its result arrives, with its duration and outcome, or at the end of its hop."""

    def __init__(self) -> None:
        self._first: str | None = None
        self._open: dict[str, tuple[dict[str, Any], str]] = {}
        self._said: set[str] = set()
        self._targets: dict[str, str] = {}
        self._asked: dict[str, str] = {}

    def _line(self, record: Mapping[str, Any], body: str, *, role: bool = True) -> str:
        if self._first is None:
            self._first = str(record.get("ts", ""))
        now = _moment({"ts": self._first})
        stamp = text.clock(str(record.get("ts", "")), now=now)
        who = str(record.get("agent_role", "") or "")
        who = "" if who == "unknown" else who
        return f"  {stamp}  {who:<{_ROLE_WIDTH}}  {body}" if role else f"  {stamp}  {body}"

    def _rule(self, record: Mapping[str, Any], body: str) -> str:
        bar = "--" if ui.is_plain() else "──"
        return self._line(record, f"{bar} {body} {bar}", role=False)

    def _tool(self, call: dict[str, Any], target: str, result: Mapping[str, Any] | None) -> str:
        payload = call["payload"]
        body = f"{payload['tool']} {target}".rstrip()
        if result is not None:
            took = _seconds(call, result)
            if took is not None:
                body += f"  {text.duration(took)}"
            outcome = result.get("payload") or {}
            if outcome.get("ok") is False:
                refused = outcome.get("decision") == "deny"
                if refused and outcome.get("denialKind") == "approval_timeout":
                    body += "  denied, nobody answered"
                else:
                    body += "  denied" if refused else "  failed"
        return self._line(call, body)

    def _flush_open(self) -> list[str]:
        lines = [self._tool(call, target, None) for call, target in self._open.values()]
        self._open.clear()
        return lines

    def _say_paused(self, payload: Mapping[str, Any], etype: str) -> list[str]:
        """The call an approval paused, said before the pause: it waits on a person, so its
        result is not coming soon and its line would otherwise follow the pause out of order."""
        call_id = str(payload.get("causedBy", ""))
        if etype != "escalation_asked" or call_id not in self._open:
            return []
        call, target = self._open[call_id]
        self._said.add(call_id)
        return [self._tool(call, target, None)]

    def _what(self, payload: Mapping[str, Any]) -> str:
        escalation = str(payload.get("escalation", ""))
        if escalation in self._asked:
            return self._asked[escalation]
        caused_by = str(payload.get("causedBy", ""))
        prompt = str(payload.get("prompt", ""))
        return self._targets.get(caused_by) or prompt_call(prompt) or _cut(prompt)

    def _escalation(self, record: Mapping[str, Any], etype: str, payload: Mapping[str, Any]) -> str:
        what = self._what(payload)
        if etype == "escalation_asked":
            self._asked[str(payload.get("escalation", ""))] = what
            return self._line(record, f"asked: {what}")
        option = str(payload.get("optionId", ""))
        if etype == "escalation_expired":
            return self._line(record, f"expired, no answer: {what}")
        if etype == "escalation_decided":
            return self._line(record, f"decided by {payload.get('policy', 'policy')}: {what}")
        verdict = (
            "denied"
            if option == "deny"
            else "approved"
            if option.startswith("approve")
            else "answered"
        )
        return self._line(record, f"{verdict}: {what}")

    def _hop_end(self, record: Mapping[str, Any], payload: Mapping[str, Any]) -> str:
        name = payload.get("step") or payload.get("role") or ""
        parts = [f"{name} {'done' if payload.get('ok') else 'failed'}"]
        usage = payload.get("usage")
        if isinstance(usage, dict):
            parts.append(f"{text.tokens(int(usage.get('input') or 0))} in")
            parts.append(f"{text.tokens(int(usage.get('output') or 0))} out")
        if payload.get("durationMs") is not None:
            parts.append(text.duration(float(payload["durationMs"]) / 1000))
        if payload.get("error"):
            parts.append(_cut(str(payload["error"])))
        return self._rule(record, _sep().join(parts))

    def _budget(self, record: Mapping[str, Any], payload: Mapping[str, Any]) -> list[str]:
        lines = []
        for bound in payload.get("bounds") or []:
            if not isinstance(bound, dict):
                continue
            left, limit = bound.get("left"), bound.get("limit")
            if not isinstance(left, (int, float)) or not isinstance(limit, (int, float)):
                continue
            if bound.get("bound") == "time":
                left_text, limit_text = text.duration(left), text.duration(limit)
            else:
                left_text, limit_text = text.tokens(int(left)), text.tokens(int(limit))
            lines.append(
                self._line(record, f"budget: {bound.get('bound')} {left_text} left of {limit_text}")
            )
        return lines

    def feed(self, r: dict[str, Any]) -> list[str]:
        """The lines *r* adds to the view."""
        etype = str(r.get("event_type", ""))
        raw = r.get("payload")
        payload: dict[str, Any] = raw if isinstance(raw, dict) else {}
        if etype == "tool_call":
            if payload.get("tool"):
                target = tool_target(_arguments(payload.get("arguments")))
                self._targets[str(payload.get("callId", ""))] = target
                self._open[str(payload.get("callId", ""))] = (r, target)
            return []
        if etype == "tool_result":
            call_id = str(payload.get("callId", ""))
            opened = self._open.pop(call_id, None)
            if call_id in self._said or not opened or not payload.get("tool"):
                return []
            return [self._tool(opened[0], opened[1], r)]
        if etype == "llm_call":
            parts = [f"model {payload.get('model') or '?'}"]
            if payload.get("inputTokens") is not None or payload.get("outputTokens") is not None:
                parts.append(
                    f"{text.tokens(int(payload.get('inputTokens') or 0))} in{_sep()}"
                    f"{text.tokens(int(payload.get('outputTokens') or 0))} out"
                )
            if payload.get("ok") is False:
                parts.append(f"failed: {payload.get('failureKind') or 'unknown'}")
            if r.get("duration_ms") is not None:
                parts.append(text.duration(float(r["duration_ms"]) / 1000))
            return [self._line(r, "  ".join(parts))]
        if etype == "hop_started":
            model = f" ({payload['model']})" if payload.get("model") else ""
            return [self._rule(r, f"{payload.get('step') or payload.get('role') or ''}{model}")]
        if etype == "hop_finished":
            return [*self._flush_open(), self._hop_end(r, payload)]
        if etype in (
            "escalation_asked",
            "escalation_resolved",
            "escalation_expired",
            "escalation_decided",
        ):
            return [*self._say_paused(payload, etype), self._escalation(r, etype, payload)]
        if etype == "error":
            return [self._line(r, f"error: {_cut(str(payload.get('text', '')))}")]
        if etype == "budget_warning":
            return self._budget(r, payload)
        if etype == "session_end":
            return [
                *self._flush_open(),
                self._line(r, f"ended: {payload.get('status', '?')}", role=False),
            ]
        return []

    def flush(self) -> list[str]:
        """The lines still held back, when the trace has ended."""
        return self._flush_open()


def trace_lines(records: Sequence[dict[str, Any]], *, everything: bool) -> list[str]:
    """The lines of a whole trace."""
    if everything:
        return [event_line(r) for r in records]
    view = TraceView()
    lines = [line for r in records for line in view.feed(r)]
    return lines + view.flush()


def trace_file(project: str, task_id: str) -> Path:
    """Where *task_id*'s trace is."""
    return _trace.project_trace_dir(project) / f"agent:{project}:{task_id}.jsonl"


def follow(path: Path, emit: Callable[[str], None], *, everything: bool) -> None:
    """Emit lines as events are written; return once the session has ended."""
    seen = 0
    view = TraceView()
    with contextlib.suppress(KeyboardInterrupt):
        while True:
            records = _trace.read_trace(path)
            for r in records[seen:]:
                for line in [event_line(r)] if everything else view.feed(r):
                    emit(line)
            seen = len(records)
            if any(r.get("event_type") == "session_end" for r in records):
                for line in view.flush():
                    emit(line)
                return
            time.sleep(TAIL_POLL_S)
