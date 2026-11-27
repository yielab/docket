"""What the client reads from Linear: a comment and an issue with its comments."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Comment:
    id: str
    body: str
    created_at: str
    user_id: str | None


@dataclass(frozen=True)
class Issue:
    id: str
    identifier: str
    title: str
    description: str
    team_key: str
    comments: tuple[Comment, ...]
