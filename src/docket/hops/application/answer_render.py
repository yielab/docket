"""One answered question as text: the line the Lead's ``## Operator answers`` and an ``input``
step's operator hop both show, so a later hop reads an answer the same way wherever it meets it."""

from __future__ import annotations

import json as _json

from docket.tasks.domain.parts import Answer

__all__ = ["render_answer_value"]


def render_answer_value(entry: Answer) -> str:
    """One answered entry's ``A: ...`` line: for an ``accept`` the chosen option (label and id),
    then the single ``answer`` property's value or the content as JSON; else a plain marker."""
    action = entry.action
    if action == "accept":
        content = entry.content or {}
        parts: list[str] = []
        if entry.option_id is not None:
            named = f"{entry.option_label} (option {entry.option_id})" if entry.option_label else ""
            parts.append(named or f"option {entry.option_id}")
        if list(content.keys()) == ["answer"]:
            parts.append(str(content["answer"]))
        elif content or not parts:
            parts.append(_json.dumps(content, sort_keys=True))
        return " ".join(parts)
    if action == "decline":
        return "(declined)"
    if action == "cancel":
        return "(cancelled)"
    return "(no answer)"
