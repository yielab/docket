"""A prompt's ``tests`` file: its cases and assertions, the run against one model, and the record
of the result per model and prompt hash.

The file format is specs/functional/config-format.spec.md, "The ``prompt`` kind" requirement 8;
the record and the floor that reads it are specs/functional/model-profiles.spec.md, "Prompt
variants and the floor". ``run_cases`` sends each case as one exchange through whatever
``ChatBackend`` it is given, so the caller decides which model answers. The record is written only
by ``platform/store.py``, under ``Home.prompt_tests_file``.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml  # type: ignore[import-untyped]

from docket.agent.ports import ChatBackend, ToolCall, ToolSpec, estimate_tokens, system, user
from docket.kernel.errors import InvalidInput
from docket.kernel.handoff import (
    HANDOFF_DESCRIPTION,
    HANDOFF_TOOL,
    HANDOFF_V1_PARAMETERS,
    parse_handoff_call,
)
from docket.kernel.home import current_home
from docket.pipeline.domain import gates as _gates
from docket.pipeline.domain import plan as _plan
from docket.pipeline.domain import spec as _spec
from docket.platform import read_json, read_modify_write

ASSERTIONS = (
    "contains",
    "notContains",
    "matches",
    "matchesSchema",
    "calledHandoff",
    "underTokens",
    "verdict",
)
PASS = "pass"
FAIL = "fail"
REPLY_CHARS = 2000
ARGUMENT_CHARS = 2000

_HANDOFF_SPEC = ToolSpec(
    name=HANDOFF_TOOL,
    description=HANDOFF_DESCRIPTION,
    parameters=HANDOFF_V1_PARAMETERS,
)
_JSON_TYPES: dict[str, tuple[type, ...]] = {
    "object": (dict,),
    "array": (list,),
    "string": (str,),
    "number": (int, float),
    "integer": (int,),
    "boolean": (bool,),
    "null": (type(None),),
}


class PromptTestsError(InvalidInput):
    """The tests file is not valid, or a run could not be made."""


@dataclass(frozen=True)
class Assertion:
    kind: str
    value: Any


@dataclass(frozen=True)
class PromptCase:
    name: str
    input: str
    assertions: tuple[Assertion, ...]


@dataclass(frozen=True)
class AssertionOutcome:
    """One assertion against one reply; ``reason`` is ``None`` when it held."""

    kind: str
    value: Any
    result: str
    reason: str | None


@dataclass(frozen=True)
class ToolCallDetail:
    """One tool call of a reply: its name and each argument, a string cut to ``ARGUMENT_CHARS``."""

    name: str
    arguments: dict[str, str]

    def as_json(self) -> dict[str, Any]:
        return {"name": self.name, "arguments": self.arguments}


def _detail(call: ToolCall) -> ToolCallDetail:
    try:
        parsed = call.parsed_arguments()
    except InvalidInput:
        return ToolCallDetail(call.name, {"arguments": call.arguments[:ARGUMENT_CHARS]})
    return ToolCallDetail(
        call.name,
        {
            key: (value if isinstance(value, str) else json.dumps(value))[:ARGUMENT_CHARS]
            for key, value in parsed.items()
        },
    )


@dataclass(frozen=True)
class CaseOutcome:
    """One case's reply, cut to ``REPLY_CHARS``; ``error`` is set only when the call failed."""

    name: str
    result: str
    assertions: tuple[AssertionOutcome, ...]
    output_tokens: int
    reply: str
    tool_calls: tuple[ToolCallDetail, ...]
    error: str | None = None

    def as_json(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "result": self.result,
            "assertions": [
                {"kind": a.kind, "value": a.value, "result": a.result, "reason": a.reason}
                for a in self.assertions
            ],
            "outputTokens": self.output_tokens,
            "reply": self.reply,
            "toolCalls": [c.as_json() for c in self.tool_calls],
            "error": self.error,
        }


@dataclass(frozen=True)
class PromptTestResult:
    """``result`` is ``pass`` only when every assertion of every case held; ``failed`` names the
    cases that did not pass."""

    result: str
    cases: int
    failed: tuple[str, ...]
    lines: tuple[str, ...] = ()
    details: tuple[CaseOutcome, ...] = ()


def _refuse(path: Path, where: str, message: str) -> PromptTestsError:
    return PromptTestsError(f"{path}: {where}: {message}")


def _assertion(path: Path, where: str, raw: Any) -> Assertion:
    if not isinstance(raw, dict) or len(raw) != 1:
        raise _refuse(path, where, "an assertion is a mapping with one key")
    ((kind, value),) = raw.items()
    if kind not in ASSERTIONS:
        raise _refuse(path, where, f"unknown assertion {kind!r}; valid: {', '.join(ASSERTIONS)}")
    ok = {
        "contains": isinstance(value, str) and bool(value),
        "notContains": isinstance(value, str) and bool(value),
        "matches": isinstance(value, str) and bool(value),
        "matchesSchema": isinstance(value, dict),
        "calledHandoff": isinstance(value, bool),
        "underTokens": isinstance(value, int) and not isinstance(value, bool) and value > 0,
        "verdict": isinstance(value, str) and bool(value),
    }[kind]
    if not ok:
        raise _refuse(path, where, f"{kind} has a value of the wrong type")
    if kind in ("matches", "verdict"):
        try:
            re.compile(value)
        except re.error as exc:
            raise _refuse(path, where, f"{kind} is not a regular expression: {exc}") from exc
    return Assertion(kind, value)


def load_cases(path: str | Path) -> list[PromptCase]:
    """The cases of the tests file *path*; ``PromptTestsError`` names the file and the case."""
    file = Path(path)
    try:
        raw = yaml.safe_load(file.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise PromptTestsError(f"{file}: cannot read tests: {exc}") from exc
    cases = raw.get("cases") if isinstance(raw, dict) else None
    if not isinstance(cases, list) or not cases:
        raise _refuse(file, "cases", "a non-empty list is required")
    result: list[PromptCase] = []
    for index, case in enumerate(cases, start=1):
        where = f"case {index}"
        if not isinstance(case, dict) or not isinstance(case.get("input"), str):
            raise _refuse(file, where, "a case has an `input` string")
        where = f"case {case.get('name') or index}"
        asserts = case.get("assert")
        if not isinstance(asserts, list) or not asserts:
            raise _refuse(file, where, "`assert` is a non-empty list")
        result.append(
            PromptCase(
                str(case.get("name") or f"case {index}"),
                case["input"],
                tuple(_assertion(file, where, a) for a in asserts),
            )
        )
    return result


def _schema_problem(value: Any, schema: Mapping[str, Any], at: str = "$") -> str | None:
    """Why *value* does not satisfy *schema* (``type``, ``properties``, ``required``, ``items``,
    ``enum``), or ``None``."""
    kind = schema.get("type")
    if kind is not None:
        types = _JSON_TYPES.get(str(kind), ())
        wrong_bool = isinstance(value, bool) and kind in ("number", "integer")
        if not isinstance(value, types) or wrong_bool:
            return f"{at} is not of type {kind}"
    if "enum" in schema and value not in schema["enum"]:
        return f"{at} is not one of {schema['enum']}"
    if isinstance(value, dict):
        for key in schema.get("required", []):
            if key not in value:
                return f"{at}.{key} is required"
        for key, sub in schema.get("properties", {}).items():
            if key in value:
                problem = _schema_problem(value[key], sub, f"{at}.{key}")
                if problem:
                    return problem
    if isinstance(value, list) and isinstance(schema.get("items"), dict):
        for index, item in enumerate(value):
            problem = _schema_problem(item, schema["items"], f"{at}[{index}]")
            if problem:
                return problem
    return None


def _reviewer_gate() -> _gates.VerdictGate:
    """The gate the default pipeline's Reviewer is read by, the one a hop's verdict is parsed with."""
    for step in _spec.default_pipeline().steps:
        if step.id == "reviewer" and isinstance(step.gate, _gates.VerdictGate):
            return step.gate
    raise PromptTestsError("the default pipeline has no Reviewer verdict gate")


def _verdict_of(text: str, calls: list[ToolCall]) -> str | None:
    """The verdict a hop would be read as giving: the last ``handoff`` call's declared one, else
    the last marker line of *text*, in upper case."""
    declared = None
    for call in calls:
        if call.name == HANDOFF_TOOL:
            try:
                handoff = parse_handoff_call(call.parsed_arguments())
            except InvalidInput:
                continue
            declared = handoff.verdict if handoff is not None else declared
    found = _plan.parse_verdict(_reviewer_gate(), text, declared)
    return None if found is None else found.upper()


def _check(assertion: Assertion, text: str, calls: list[ToolCall], tokens: int) -> str | None:
    """The failure message of *assertion* against one reply, or ``None`` when it holds."""
    called = [call.name for call in calls]
    if assertion.kind == "contains":
        return None if assertion.value in text else f"reply lacks {assertion.value!r}"
    if assertion.kind == "notContains":
        return None if assertion.value not in text else f"reply holds {assertion.value!r}"
    if assertion.kind == "matches":
        found = re.search(assertion.value, text)
        return None if found else f"reply does not match {assertion.value!r}"
    if assertion.kind == "verdict":
        verdict = _verdict_of(text, calls)
        if verdict is None:
            return "no verdict in the handoff call or the reply"
        found = re.search(assertion.value, verdict)
        return None if found else f"verdict {verdict} does not match {assertion.value!r}"
    if assertion.kind == "calledHandoff":
        did = HANDOFF_TOOL in called
        return (
            None
            if did == assertion.value
            else f"calledHandoff is {did}, expected {assertion.value}"
        )
    if assertion.kind == "underTokens":
        return (
            None if tokens < assertion.value else f"{tokens} output tokens, limit {assertion.value}"
        )
    try:
        document = json.loads(text)
    except ValueError:
        return "reply is not a JSON document"
    return _schema_problem(document, assertion.value)


def run_cases(
    text: str, cases: list[PromptCase], backend: ChatBackend, *, handoff: bool = False
) -> PromptTestResult:
    """Send each case as one exchange (*text* as the system message, the case's input as the user
    message; a ``handoff`` tool is offered when *handoff*) and check its assertions."""
    failed: list[str] = []
    lines: list[str] = []
    details: list[CaseOutcome] = []
    for case in cases:
        response = backend.complete(
            [system(text), user(case.input)], tools=[_HANDOFF_SPEC] if handoff else ()
        )
        if not response.ok:
            error = f"model call failed: {response.error or response.failure_kind}"
            problems = [error]
            outcome = CaseOutcome(case.name, FAIL, (), 0, "", (), error)
        else:
            reply = response.message.content
            tokens = response.usage.output_tokens or estimate_tokens(reply)
            calls = list(response.tool_calls)
            checked = tuple(
                AssertionOutcome(a.kind, a.value, FAIL if m else PASS, m)
                for a in case.assertions
                for m in [_check(a, reply, calls, tokens)]
            )
            problems = [a.reason for a in checked if a.reason is not None]
            outcome = CaseOutcome(
                case.name,
                FAIL if problems else PASS,
                checked,
                tokens,
                reply[:REPLY_CHARS],
                tuple(_detail(call) for call in calls),
            )
        if problems:
            failed.append(case.name)
        details.append(outcome)
        lines.append(
            f"{FAIL if problems else PASS}  {case.name}" + "".join(f"\n      {p}" for p in problems)
        )
    return PromptTestResult(
        FAIL if failed else PASS, len(cases), tuple(failed), tuple(lines), tuple(details)
    )


def recorded(model: str, sha256: str) -> dict[str, Any] | None:
    """The record of *model* on the prompt hash *sha256*, or ``None`` when it was never run."""
    results = read_json(current_home().prompt_tests_file).get("results", {})
    found = results.get(model, {}).get(sha256) if isinstance(results, dict) else None
    return found if isinstance(found, dict) else None


def record(model: str, sha256: str, prompt: str, outcome: PromptTestResult) -> dict[str, Any]:
    """Store *outcome* for *model* and *sha256*, replacing an earlier record, and return it."""
    entry = {
        "prompt": prompt,
        "result": outcome.result,
        "cases": outcome.cases,
        "failed": list(outcome.failed),
    }

    def _apply(doc: dict[str, Any]) -> dict[str, Any]:
        doc.setdefault("results", {}).setdefault(model, {})[sha256] = entry
        return doc

    read_modify_write(current_home().prompt_tests_file, _apply)
    return entry
