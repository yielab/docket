"""Which comments are commands, and whose commands are acted on. Pure: no I/O."""

from __future__ import annotations

import re
from collections.abc import Collection
from dataclasses import dataclass

from docket_linear.domain import Comment

_ANSWER = re.compile(r"/answer[ \t]+([0-9]+)(?:[ \t]+(.+))?", re.DOTALL)


@dataclass(frozen=True)
class Start:
    """Hand the issue to docket."""


@dataclass(frozen=True)
class Stop:
    """Cancel the issue's task."""


@dataclass(frozen=True)
class Answer:
    number: int
    note: str


Command = Start | Stop | Answer


def parse(body: str) -> Command | None:
    """The command a whole comment is, or ``None``; text around a command makes it no command."""
    text = body.strip()
    if text == "/start":
        return Start()
    if text == "/stop":
        return Stop()
    found = _ANSWER.fullmatch(text)
    if found is None:
        return None
    return Answer(int(found.group(1)), (found.group(2) or "").strip())


def command_of(comment: Comment, listed: Collection[str]) -> Command | None:
    """The command *comment* gives, only when its author is a listed user."""
    if comment.user_id is None or comment.user_id not in listed:
        return None
    return parse(comment.body)
