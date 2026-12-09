"""The ``when.args`` predicate of a policy: a mapping from an argument path to exactly one
comparison (``eq ne gt gte lt lte in``) over a tool call's arguments. :func:`validate_args`
checks the shape at load; :func:`args_match` evaluates it against a call and reports, beside the
verdict, a reason when a numeric operator meets a present value that is not a number, which the
evaluator turns into a block (a broken rule fails closed)."""

from __future__ import annotations

from typing import Any

_NUMERIC: dict[str, str] = {"gt": ">", "gte": ">=", "lt": "<", "lte": "<="}
OPERATORS: tuple[str, ...] = ("eq", "ne", "in", *_NUMERIC)
_MISSING = object()


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def validate_args(args: Any, label: str) -> str:
    """'' when *args* is a well-formed ``when.args`` mapping, else the error naming the path and
    operator at fault."""
    if not isinstance(args, dict) or not args:
        return f"{label}: when.args must be a non-empty mapping of argument path to comparison"
    for path, comparison in args.items():
        if not isinstance(path, str) or not path.strip():
            return f"{label}: when.args path must be a non-empty string, got {path!r}"
        if not isinstance(comparison, dict) or len(comparison) != 1:
            return f"{label}: when.args.{path} must be a mapping with exactly one operator"
        ((op, value),) = comparison.items()
        if op not in OPERATORS:
            return (
                f"{label}: when.args.{path}: unknown operator {op!r} "
                f"(valid: {', '.join(OPERATORS)})"
            )
        if op == "in" and not (isinstance(value, list) and value):
            return f"{label}: when.args.{path}.in must be a non-empty list"
        if op in _NUMERIC and not _is_number(value):
            return f"{label}: when.args.{path}.{op} must be a number"
    return ""


def _lookup(call_args: dict[str, Any], path: str) -> Any:
    """The value at dotted *path*, or ``_MISSING`` when any step is absent or not an object."""
    node: Any = call_args
    for step in path.split("."):
        if not isinstance(node, dict) or step not in node:
            return _MISSING
        node = node[step]
    return node


def _same(a: Any, b: Any) -> bool:
    """Equality by value with no coercion: ``"10"`` is not ``10`` and ``True`` is not ``1``."""
    return isinstance(a, bool) == isinstance(b, bool) and bool(a == b)


def _holds(op: str, expected: Any, actual: Any) -> bool | None:
    """The comparison's verdict, or ``None`` for a numeric operator over a non-number."""
    if op == "eq":
        return _same(actual, expected)
    if op == "ne":
        return not _same(actual, expected)
    if op == "in":
        return any(_same(actual, item) for item in expected)
    if not _is_number(actual):
        return None
    return bool(
        actual > expected
        if op == "gt"
        else actual >= expected
        if op == "gte"
        else actual < expected
        if op == "lt"
        else actual <= expected
    )


def args_match(args: dict[str, Any], call_args: dict[str, Any]) -> tuple[bool, str]:
    """``(holds, broken)``: whether every comparison holds (an absent argument never does) and,
    for a numeric operator over a present non-number, the reason, else ``""``."""
    holds, broken = True, ""
    for path, comparison in args.items():
        actual = _lookup(call_args, path)
        if actual is _MISSING:
            holds = False
            continue
        ((op, expected),) = comparison.items()
        verdict = _holds(op, expected, actual)
        if verdict is None:
            broken = broken or (
                f"argument {path!r} is {actual!r}, not a number, under the numeric operator "
                f"{op!r}; the rule cannot be applied, so the call is blocked"
            )
        elif not verdict:
            holds = False
    return holds, broken
