"""The query of a records-check step: the syntactic filter that refuses what is plainly not one
``SELECT``, and the report a failed check carries. Pure; the read-only connection that runs the
query, and its authorizer, are the guarantee (specs/functional/pod-records.spec.md, requirement 10).
See specs/functional/pipeline-format.spec.md ("Records-check steps")."""

from __future__ import annotations

from collections.abc import Iterator

from docket.kernel.records_port import Rows

_OPENING_KEYWORDS = ("SELECT", "WITH")
_PARAMETER_MARKS = ":@$"
TASK_PARAMETER = ":task"
_CLOSERS = {"'": "'", '"': '"', "`": "`", "[": "]"}


class _Unterminated(ValueError):
    """A quote or a comment the statement never closes; the message says which."""


def _skip_quoted(sql: str, start: int) -> int:
    """The index after the quoted name or string that opens at *start* (a doubled closer is one
    character of it, except in a ``[bracketed]`` name)."""
    closer = _CLOSERS[sql[start]]
    i = start + 1
    while i < len(sql):
        if sql[i] == closer:
            if closer != "]" and sql.startswith(closer, i + 1):
                i += 2
                continue
            return i + 1
        i += 1
    raise _Unterminated(f"has an unterminated quote ({sql[start]})")


def _tokens(sql: str) -> Iterator[str]:
    """The statement's tokens without its comments: a word as itself (``$`` may continue one, as in
    SQLite), ``;`` and ``?`` as themselves, a named parameter (``:``, ``@`` or ``$`` and the word
    after it) as itself, a quoted piece as ``'`` and any other character as ``~``."""
    i, size = 0, len(sql)
    while i < size:
        ch = sql[i]
        if sql.startswith("--", i):
            end = sql.find("\n", i)
            i = size if end < 0 else end + 1
        elif sql.startswith("/*", i):
            end = sql.find("*/", i + 2)
            if end < 0:
                raise _Unterminated("has an unterminated comment")
            i = end + 2
        elif ch in _CLOSERS:
            i = _skip_quoted(sql, i)
            yield "'"
        elif ch.isalnum() or ch == "_":
            j = i
            while j < size and (sql[j].isalnum() or sql[j] in "_$"):
                j += 1
            yield sql[i:j]
            i = j
        elif ch in _PARAMETER_MARKS:
            j = i + 1
            while j < size and (sql[j].isalnum() or sql[j] in "_$"):
                j += 1
            yield sql[i:j]
            i = j
        else:
            i += 1
            if not ch.isspace():
                yield ch if ch in ";?" else "~"


def check_problem(sql: str) -> str | None:
    """Why *sql* cannot be a records check, or ``None``: it must be one non-empty ``SELECT`` (or
    ``WITH ... SELECT``) statement, a closing ``;`` allowed, and its only parameter ``:task``, the
    id of the task the step runs in. A syntactic filter, not the guarantee."""
    try:
        tokens = list(_tokens(sql)) if isinstance(sql, str) else []
    except _Unterminated as exc:
        return str(exc)
    if not tokens:
        return "must not be empty"
    if tokens[0].upper() not in _OPENING_KEYWORDS:
        return f"must be one SELECT statement, not {tokens[0].upper()}"
    if ";" in tokens[:-1]:
        return "must be one statement: text follows a ';'"
    for token in tokens:
        if token == "?":
            return f"uses a positional '?', which nothing binds; name the task as {TASK_PARAMETER}"
        if token[0] in _PARAMETER_MARKS and token != TASK_PARAMETER:
            return (
                f"uses the parameter {token}; the only parameter a check can name is "
                f"{TASK_PARAMETER}"
            )
    return None


def check_report(message: str, result: Rows) -> str:
    """What a failed check says: *message* (or a default), then each kept row of *result* as one
    line of ``column=value`` pairs, then how many more rows were cut."""
    lines = [message.strip() or "the check returned rows"]
    for row in result.rows:
        cells = zip(result.columns, row, strict=True)
        lines.append(
            " ".join(f"{name}={str(value).replace(chr(10), ' ')}" for name, value in cells)
        )
    if result.cut:
        lines.append(f"(+{result.cut} more)")
    return "\n".join(lines)
