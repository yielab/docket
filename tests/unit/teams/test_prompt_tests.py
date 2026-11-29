"""``teams.prompt_tests``: the tests file, a run against a model, and the record per hash."""

from __future__ import annotations

from pathlib import Path

import pytest

from docket.agent.ports import ChatMessage, ChatResponse, TokenUsage, ToolCall, ToolSpec
from docket.kernel.handoff import HANDOFF_DESCRIPTION, HANDOFF_V1_PARAMETERS
from docket.teams import prompt_tests as pt

SUBJECT = "docket.teams.prompt_tests"


class _Model:
    """Answers each exchange with the next scripted response and keeps what it was asked."""

    def __init__(self, *responses: ChatResponse) -> None:
        self._responses = list(responses)
        self.tools: list[list[str]] = []
        self.specs: list[ToolSpec] = []
        self.sent: list[list[ChatMessage]] = []

    def complete(
        self, messages: list[ChatMessage], *, tools: list[ToolSpec] = (), **_kw: object
    ) -> ChatResponse:  # type: ignore[assignment]
        self.sent.append(list(messages))
        self.tools.append([t.name for t in tools])
        self.specs.extend(tools)
        return self._responses.pop(0)


def _say(text: str, *calls: str, out: int = 0, args: str = "{}") -> ChatResponse:
    message = ChatMessage(
        role="assistant",
        content=text,
        tool_calls=[ToolCall(id=f"c{i}", name=n, arguments=args) for i, n in enumerate(calls)],
    )
    return ChatResponse(ok=True, message=message, usage=TokenUsage(output_tokens=out))


def _tests(tmp_path: Path, body: str) -> Path:
    path = tmp_path / "p.tests.yaml"
    path.write_text(body, encoding="utf-8")
    return path


_FULL = """
cases:
  - name: approves
    input: "diff: ok"
    assert:
      - contains: APPROVE
      - calledHandoff: true
      - underTokens: 50
"""


def test_a_tests_file_parses_into_cases_and_assertions(tmp_path: Path) -> None:
    (case,) = pt.load_cases(_tests(tmp_path, _FULL))

    assert (case.name, case.input) == ("approves", "diff: ok")
    assert [a.kind for a in case.assertions] == ["contains", "calledHandoff", "underTokens"]


@pytest.mark.parametrize(
    ("body", "message"),
    [
        ("cases: []", "non-empty list"),
        ("cases:\n  - input: x\n    assert: []", "non-empty list"),
        (
            "cases:\n  - input: x\n    assert:\n      - startsWith: a",
            "unknown assertion 'startsWith'",
        ),
        ("cases:\n  - input: x\n    assert:\n      - underTokens: -1", "wrong type"),
        ("cases:\n  - name: n\n    input: x\n    assert:\n      - matches: '('", "case n.*matches"),
        ("cases:\n  - input: x\n    assert:\n      - matches: ''", "wrong type"),
        ("cases:\n  - input: x\n    assert:\n      - notContains: 3", "wrong type"),
        ("cases:\n  - name: n\n    assert:\n      - contains: a", "`input` string"),
    ],
)
def test_a_bad_tests_file_is_refused_naming_the_file(
    tmp_path: Path, body: str, message: str
) -> None:
    path = _tests(tmp_path, body)

    with pytest.raises(pt.PromptTestsError, match=message) as raised:
        pt.load_cases(path)

    assert str(path) in str(raised.value)


def test_a_reply_that_meets_every_assertion_passes_and_a_handoff_tool_is_offered(
    tmp_path: Path,
) -> None:
    model = _Model(_say("APPROVE, looks fine", "handoff", out=10))

    outcome = pt.run_cases(
        "You review.", pt.load_cases(_tests(tmp_path, _FULL)), model, handoff=True
    )

    assert (outcome.result, outcome.cases, outcome.failed) == ("pass", 1, ())
    assert model.tools == [["handoff"]]
    assert [m.role for m in model.sent[0]] == ["system", "user"]


def test_the_offered_handoff_is_the_tool_a_live_turn_is_offered(tmp_path: Path) -> None:
    model = _Model(_say("APPROVE", "handoff"))

    pt.run_cases("You review.", pt.load_cases(_tests(tmp_path, _FULL)), model, handoff=True)

    (spec,) = model.specs
    assert spec.description == HANDOFF_DESCRIPTION
    assert spec.parameters == HANDOFF_V1_PARAMETERS


def test_a_model_that_never_calls_handoff_fails_the_case(tmp_path: Path) -> None:
    model = _Model(_say("APPROVE", out=10))

    outcome = pt.run_cases("You review.", pt.load_cases(_tests(tmp_path, _FULL)), model)

    assert (outcome.result, outcome.failed) == ("fail", ("approves",))
    assert model.tools == [[]]
    assert "calledHandoff is False" in outcome.lines[0]


def test_under_tokens_reads_the_reported_output_and_estimates_when_none_is_reported(
    tmp_path: Path,
) -> None:
    body = "cases:\n  - input: x\n    assert:\n      - underTokens: 5\n"
    cases = pt.load_cases(_tests(tmp_path, body))

    assert pt.run_cases("s", cases, _Model(_say("a", out=4))).result == "pass"
    assert pt.run_cases("s", cases, _Model(_say("a", out=9))).result == "fail"
    assert pt.run_cases("s", cases, _Model(_say("x" * 400))).result == "fail"


def test_matches_schema_checks_the_reply_as_json(tmp_path: Path) -> None:
    body = (
        "cases:\n  - input: x\n    assert:\n      - matchesSchema:\n"
        "          type: object\n          required: [verdict]\n"
        "          properties:\n            verdict: {enum: [APPROVE, REQUEST-CHANGES]}\n"
    )
    cases = pt.load_cases(_tests(tmp_path, body))

    assert pt.run_cases("s", cases, _Model(_say('{"verdict": "APPROVE"}'))).result == "pass"
    assert pt.run_cases("s", cases, _Model(_say('{"verdict": "MAYBE"}'))).result == "fail"
    assert pt.run_cases("s", cases, _Model(_say("{}"))).result == "fail"
    assert pt.run_cases("s", cases, _Model(_say("not json"))).result == "fail"


def test_not_contains_fails_a_reply_that_holds_the_text(tmp_path: Path) -> None:
    body = 'cases:\n  - input: x\n    assert:\n      - notContains: "TODO"\n'
    cases = pt.load_cases(_tests(tmp_path, body))

    assert pt.run_cases("s", cases, _Model(_say("all done"))).result == "pass"
    failed = pt.run_cases("s", cases, _Model(_say("TODO: later")))
    assert failed.result == "fail"
    assert "reply holds 'TODO'" in failed.lines[0]


def test_matches_searches_the_reply_for_the_pattern(tmp_path: Path) -> None:
    body = 'cases:\n  - input: x\n    assert:\n      - matches: "^APPROVE$"\n'
    cases = pt.load_cases(_tests(tmp_path, body))

    assert pt.run_cases("s", cases, _Model(_say("APPROVE"))).result == "pass"
    assert pt.run_cases("s", cases, _Model(_say("APPROVE it"))).result == "fail"
    assert pt.run_cases("s", cases, _Model(_say("so\nAPPROVE"))).result == "fail"
    multi = 'cases:\n  - input: x\n    assert:\n      - matches: "(?m)^APPROVE$"\n'
    assert (
        pt.run_cases(
            "s", pt.load_cases(_tests(tmp_path, multi)), _Model(_say("so\nAPPROVE"))
        ).result
        == "pass"
    )


def test_each_case_keeps_its_assertions_reply_tokens_and_tool_calls(tmp_path: Path) -> None:
    model = _Model(_say("APPROVE " + "x" * 3000, "handoff", out=7))

    outcome = pt.run_cases("s", pt.load_cases(_tests(tmp_path, _FULL)), model, handoff=True)

    (case,) = outcome.details
    assert (case.name, case.result, case.output_tokens) == ("approves", "pass", 7)
    assert [(c.name, c.arguments) for c in case.tool_calls] == [("handoff", {})]
    assert case.reply == ("APPROVE " + "x" * 3000)[:2000]
    assert case.error is None
    assert [(a.kind, a.value, a.result) for a in case.assertions] == [
        ("contains", "APPROVE", "pass"),
        ("calledHandoff", True, "pass"),
        ("underTokens", 50, "pass"),
    ]
    assert all(a.reason is None for a in case.assertions)


def test_a_failed_assertion_carries_its_reason(tmp_path: Path) -> None:
    outcome = pt.run_cases("s", pt.load_cases(_tests(tmp_path, _FULL)), _Model(_say("no", out=9)))

    (case,) = outcome.details
    by_kind = {a.kind: a for a in case.assertions}
    assert by_kind["contains"].result == "fail"
    assert by_kind["contains"].reason == "reply lacks 'APPROVE'"


def test_a_failed_model_call_is_a_failed_case_with_an_error(tmp_path: Path) -> None:
    body = "cases:\n  - input: x\n    assert:\n      - contains: a\n"
    model = _Model(ChatResponse(ok=False, error="HTTP 500"))

    (case,) = pt.run_cases("s", pt.load_cases(_tests(tmp_path, body)), model).details

    assert (case.result, case.assertions, case.reply) == ("fail", (), "")
    assert case.error is not None and "HTTP 500" in case.error


def test_a_failed_model_call_fails_the_case(tmp_path: Path) -> None:
    body = "cases:\n  - input: x\n    assert:\n      - contains: a\n"
    model = _Model(ChatResponse(ok=False, error="HTTP 500"))

    outcome = pt.run_cases("s", pt.load_cases(_tests(tmp_path, body)), model)

    assert outcome.result == "fail"
    assert "HTTP 500" in outcome.lines[0]


def test_a_record_is_kept_per_model_and_hash() -> None:
    assert pt.recorded("local/m", "abc") is None

    pt.record("local/m", "abc", "hop/reviewer", pt.PromptTestResult("fail", 2, ("a",)))
    pt.record("local/m", "def", "hop/reviewer", pt.PromptTestResult("pass", 2, ()))

    assert pt.recorded("local/m", "abc") == {
        "prompt": "hop/reviewer",
        "result": "fail",
        "cases": 2,
        "failed": ["a"],
    }
    assert pt.recorded("local/m", "def") is not None
    assert pt.recorded("other/m", "abc") is None


def _verdict_case(tmp_path: Path, pattern: str) -> list[pt.PromptCase]:
    body = f"cases:\n  - input: x\n    assert:\n      - verdict: '{pattern}'\n"
    return pt.load_cases(_tests(tmp_path, body))


def test_a_verdict_declared_in_the_handoff_call_passes_with_no_reply_text(tmp_path: Path) -> None:
    model = _Model(_say("", "handoff", args='{"summary": "ok", "verdict": "APPROVE"}'))

    outcome = pt.run_cases("s", _verdict_case(tmp_path, "^APPROVE$"), model, handoff=True)

    assert outcome.result == "pass"
    (call,) = outcome.details[0].tool_calls
    assert (call.name, call.arguments) == ("handoff", {"summary": "ok", "verdict": "APPROVE"})
    assert outcome.details[0].as_json()["toolCalls"] == [
        {"name": "handoff", "arguments": {"summary": "ok", "verdict": "APPROVE"}}
    ]


def test_the_declared_verdict_wins_over_the_last_line_of_the_reply(tmp_path: Path) -> None:
    model = _Model(_say("REQUEST-CHANGES", "handoff", args='{"verdict": "approve"}'))

    assert pt.run_cases("s", _verdict_case(tmp_path, "^APPROVE$"), model).result == "pass"


def test_a_verdict_is_read_from_the_last_marker_line_of_the_reply(tmp_path: Path) -> None:
    model = _Model(_say("reasons\n**REQUEST-CHANGES**"), _say("APPROVE"))

    cases = _verdict_case(tmp_path, "REQUEST")

    assert pt.run_cases("s", cases, model).result == "pass"
    failed = pt.run_cases("s", cases, model)
    assert failed.result == "fail"
    assert "does not match 'REQUEST'" in failed.details[0].assertions[0].reason


def test_an_exchange_with_no_verdict_fails_a_verdict_assertion(tmp_path: Path) -> None:
    model = _Model(_say("looks fine to me", "handoff", args='{"summary": "fine"}'))

    outcome = pt.run_cases("s", _verdict_case(tmp_path, "APPROVE"), model, handoff=True)

    assert outcome.result == "fail"
    assert "no verdict" in (outcome.details[0].assertions[0].reason or "")


def test_a_tool_calls_arguments_are_cut_at_2000_characters(tmp_path: Path) -> None:
    long = "y" * 3000
    model = _Model(_say("r", "handoff", args=f'{{"summary": "{long}", "n": 3}}'))

    (case,) = pt.run_cases("s", _verdict_case(tmp_path, "x"), model).details

    (call,) = case.tool_calls
    assert call.arguments == {"summary": "y" * 2000, "n": "3"}


def test_a_verdict_that_is_not_a_regular_expression_is_refused(tmp_path: Path) -> None:
    with pytest.raises(pt.PromptTestsError, match="verdict is not a regular expression"):
        _verdict_case(tmp_path, "(")
