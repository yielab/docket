"""validate_task_options: shape and narrowing checks for the addressable-task fields."""

from __future__ import annotations

from typing import Any

import pytest

from docket.governance import policy as _policy
from docket.kernel import text as _text
from docket.tasks.domain import options as _to
from docket.teams.settings import builtin_tool_names

SUBJECT = "docket.tasks.domain.options"


# The rules the enqueue path hands in: the real tool names, policy check and prepare check.
_RULES = _to.OptionRules(
    known_tools=builtin_tool_names(),
    check_policy=_policy.task_policy_document,
    check_prepare=_text.check_command,
)


def _ok(**kw: Any) -> _to.TaskOptions:
    return _to.validate_task_options(rules=_RULES, **kw)


def test_unset_fields_are_omitted_from_the_record() -> None:
    assert _ok().model_dump(by_alias=True, exclude_none=True) == {}


def test_every_field_round_trips_verbatim() -> None:
    record = _ok(
        external_ref="A-1",
        idempotency_key="k",
        base_ref="main",
        pipeline="tdd",
        gate={"command": "make test", "timeoutS": 30, "map": {"3": "needs_human"}},
        max_tokens=100,
        restrictions={"deniedTools": ["fetch", "write"], "network": "none", "policies": []},
        autonomy="L5",
        escalation_expiry_minutes=240,
    ).model_dump(by_alias=True, exclude_none=True)
    assert record == {
        "externalRef": "A-1",
        "idempotencyKey": "k",
        "baseRef": "main",
        "pipeline": "tdd",
        "gate": {"command": "make test", "timeoutS": 30, "map": {"3": "needs_human"}},
        "maxTokens": 100,
        "restrictions": {"deniedTools": ["fetch", "write"], "network": "none", "policies": []},
        "autonomy": "L5",
        "escalationExpiryMinutes": 240,
    }


@pytest.mark.parametrize("turns", [1, 20])
def test_a_conversation_keeps_its_turn_limit_within_the_bounds(turns: int) -> None:
    options = _ok(conversation={"maxTurns": turns}).model_dump(by_alias=True, exclude_none=True)
    assert options == {"conversation": {"maxTurns": turns}}


def test_the_turn_limit_is_the_documented_constant() -> None:
    assert _to.MAX_CONVERSATION_TURNS == 20


def test_a_gate_keeps_only_the_keys_it_was_given() -> None:
    assert _ok(gate={"command": "x"}).model_dump(by_alias=True, exclude_none=True) == {
        "gate": {"command": "x"}
    }


@pytest.mark.parametrize(
    "kw",
    [
        {"external_ref": ""},
        {"external_ref": "x" * 201},
        {"external_ref": 3},
        {"idempotency_key": ""},
        {"base_ref": 1},
        {"pipeline": " "},
        {"gate": {"command": ""}},
        {"gate": {"command": "x", "timeoutS": 0}},
        {"gate": {"command": "x", "extra": 1}},
        {"gate": {"command": "x", "map": {"two": "fail"}}},
        {"gate": {"command": "x", "map": {"2": "maybe"}}},
        {"max_tokens": 0},
        {"max_tokens": True},
        {"max_tokens": 1.5},
        {"conversation": {"maxTurns": 0}},
        {"conversation": {"maxTurns": 21}},
        {"conversation": {"maxTurns": "3"}},
        {"conversation": {"maxTurns": True}},
        {"conversation": {}},
        {"conversation": {"maxTurns": 3, "extra": 1}},
        {"conversation": 3},
        {"autonomy": "L9"},
        {"autonomy": "l4"},
        {"autonomy": 4},
        {"escalation_expiry_minutes": 0},
        {"escalation_expiry_minutes": -5},
        {"escalation_expiry_minutes": True},
        {"escalation_expiry_minutes": 1.5},
        {"escalation_expiry_minutes": "30"},
        {"restrictions": []},
        {"restrictions": {"bogus": 1}},
        {"restrictions": {"deniedTools": "fetch"}},
        {"restrictions": {"policies": ["not a document"]}},
    ],
)
def test_a_wrong_shape_raises_options_error_not_restriction_error(kw: dict[str, Any]) -> None:
    with pytest.raises(_to.TaskOptionsError) as err:
        _ok(**kw)
    assert not isinstance(err.value, _to.TaskRestrictionError)


@pytest.mark.parametrize(
    "restrictions",
    [
        {"network": "open"},
        {"network": "anything"},
        {"deniedTools": ["no_such_tool"]},
        {
            "policies": [
                {
                    "kind": "policy",
                    "name": "p",
                    "appliesTo": ["*"],
                    "when": {"tool": "bash"},
                    "then": "warn",
                }
            ]
        },
        {
            "policies": [
                {"kind": "policy", "name": "p", "appliesTo": ["*"], "when": {"tool": "bash"}}
            ]
        },
        {"policies": [{"name": "p"}]},
    ],
)
def test_a_widening_restriction_raises_restriction_error(restrictions: dict[str, Any]) -> None:
    with pytest.raises(_to.TaskRestrictionError):
        _ok(restrictions=restrictions)


def test_a_block_policy_is_accepted_in_short_or_canonical_form() -> None:
    short = {
        "kind": "policy",
        "name": "p",
        "appliesTo": ["*"],
        "when": {"tool": "bash"},
        "then": "block",
    }
    canonical = {
        "kind": "policy",
        "name": "q",
        "appliesTo": "*",
        "on": "toolCall",
        "when": {"tool": "bash"},
        "then": "block",
    }
    assert _ok(restrictions={"policies": [short, canonical]}).restrictions is not None


@pytest.mark.parametrize("value", ["npm ci", "", "none"])
def test_prepare_is_kept_verbatim_even_when_blank(value: str) -> None:
    assert _ok(prepare=value).model_dump(by_alias=True, exclude_none=True) == {"prepare": value}


@pytest.mark.parametrize("value", ["a\nb", "a\x00b", "x" * 1001, 3, ["a"]])
def test_a_malformed_prepare_is_refused(value: Any) -> None:
    with pytest.raises(_to.TaskOptionsError):
        _ok(prepare=value)
