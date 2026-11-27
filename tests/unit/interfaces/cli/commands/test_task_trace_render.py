"""The steps of a trace a person follows, and the arguments a tool call is shown by."""

from __future__ import annotations

import json
from typing import Any

import pytest

from docket.interfaces.cli.commands import task_trace_render as view

SUBJECT = "docket.interfaces.cli.commands.task_trace_render"


def _event(
    etype: str, payload: dict[str, Any], *, at: str = "19:35:43.000000", role: str = "implementer"
) -> dict[str, Any]:
    stamp = f"2026-11-27T{at}Z"
    return {
        "ts": stamp[:19] + "Z",
        "ts_us": stamp,
        "agent_role": role,
        "event_type": etype,
        "payload": payload,
    }


def _call(tool: str, args: dict[str, Any], call_id: str = "c1", at: str = "19:35:43.000000") -> Any:
    return _event(
        "tool_call", {"tool": tool, "callId": call_id, "arguments": json.dumps(args)}, at=at
    )


def _result(call_id: str = "c1", at: str = "19:35:43.200000", **fields: Any) -> dict[str, Any]:
    return _event("tool_result", {"tool": "bash", "callId": call_id, "ok": True, **fields}, at=at)


def _body(line: str) -> str:
    """A line without its time and role columns."""
    return " ".join(line.split()[2:])


@pytest.mark.parametrize(
    ("args", "expected"),
    [
        ({"command": "ls -la", "timeout": 5}, "ls -la"),
        ({"path": "calc.py", "old_string": "x"}, "calc.py"),
        ({"url": "https://example.test/a"}, "https://example.test/a"),
        ({"query": "docket", "limit": 3}, "docket"),
        ({"summary": "did it", "files": []}, "did it"),
        ({}, ""),
    ],
)
def test_a_call_is_shown_by_its_most_telling_argument(args: dict[str, Any], expected: str) -> None:
    assert view.tool_target(args) == expected


def test_a_long_argument_is_cut_at_eighty_characters_with_an_ellipsis() -> None:
    shown = view.tool_target({"command": "echo " + "x" * 200})

    assert len(shown) == 80
    assert shown.endswith("…")


def test_a_prompt_names_its_call_in_the_rendering_the_gate_pins() -> None:
    prompt = (
        "tool call 'bash': 'rm' is not allowed; call=bash command=\"rm -f README.md\" timeout=5"
    )

    assert view.prompt_call(prompt) == "rm -f README.md"
    assert view.prompt_call("which store should the cache use?") == ""


class TestSteps:
    def test_machinery_events_print_nothing(self) -> None:
        events = [
            _event("request_fit", {"status": "unknown_window"}),
            _event("context_composed", {"hop": "lead"}),
            _event("prompt_composed", {"sections": []}),
            _event("process_started", {"pgid": 1}),
            _event("memory_update", {"action": "refused"}),
            _event("tool_call", {"hop": "lead", "agent": "a"}),
        ]

        assert view.trace_lines(events, everything=False) == []

    def test_a_tool_call_shows_its_argument_and_how_long_it_took(self) -> None:
        events = [_call("bash", {"command": "python -c 'print(1)'"}), _result()]

        [line] = view.trace_lines(events, everything=False)

        assert line.split()[1] == "implementer"
        assert _body(line) == "bash python -c 'print(1)' 0.2s"

    def test_a_refused_call_says_so(self) -> None:
        refused = _result(ok=False, decision="deny", denialKind="approval_timeout")

        [line] = view.trace_lines([_call("bash", {"command": "rm x"}), refused], everything=False)

        assert _body(line).endswith("denied, nobody answered")

    def test_a_call_without_a_result_is_printed_when_its_hop_ends(self) -> None:
        events = [
            _call("read", {"path": "a.py"}),
            _event("hop_finished", {"step": "impl", "ok": True}),
        ]

        lines = view.trace_lines(events, everything=False)

        assert _body(lines[0]) == "read a.py"
        assert len(lines) == 2

    def test_a_model_call_shows_the_model_tokens_and_time(self) -> None:
        call = _event(
            "llm_call", {"model": "qwen3", "inputTokens": 1800, "outputTokens": 21, "ok": True}
        )
        call["duration_ms"] = 7100

        [line] = view.trace_lines([call], everything=False)

        assert _body(line) in (
            "model qwen3 1.8k in · 21 out 7s",
            "model qwen3 1.8k in - 21 out 7s",
        )

    def test_a_question_to_a_person_names_the_call_and_how_it_ended(self) -> None:
        asked = {"escalation": "esc-1", "causedBy": "c1", "prompt": 'call=bash command="rm x"'}
        events = [
            _call("bash", {"command": "rm x"}),
            _event("escalation_asked", asked),
            _event("escalation_expired", {"escalation": "esc-1", "by": "timeout"}),
            _result(ok=False, decision="deny"),
        ]

        lines = [_body(line) for line in view.trace_lines(events, everything=False)]

        assert lines == ["bash rm x", "asked: rm x", "expired, no answer: rm x"]

    def test_a_hop_starts_and_ends_as_a_rule(self) -> None:
        events = [
            _event("hop_started", {"step": "lead", "model": "local/q"}),
            _event(
                "hop_finished",
                {
                    "step": "lead",
                    "ok": True,
                    "usage": {"input": 1172, "output": 167},
                    "durationMs": 8000,
                },
            ),
        ]

        start, end = view.trace_lines(events, everything=False)

        assert start.split()[1:] == ["--", "lead", "(local/q)", "--"]
        assert "lead done" in end and "1.2k in" in end and "167 out" in end and "8s" in end

    def test_all_prints_one_line_per_event(self) -> None:
        events = [_event("request_fit", {}), _call("bash", {"command": "ls"}), _result()]

        lines = view.trace_lines(events, everything=True)

        assert len(lines) == 3
        assert "request_fit" in lines[0] and "tool=bash" in lines[1]
