"""The state file: which issue follows which task, and what was already written or handled."""

from __future__ import annotations

import json
import os
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

VERSION = 1


class StateError(Exception):
    """The file is not a state this client wrote; it is left as it was."""


@dataclass
class IssueState:
    identifier: str
    pod: str
    task: str
    announced: set[str] = field(default_factory=set)
    handled: set[str] = field(default_factory=set)
    esc_seq: int = 0
    final: bool = False

    def to_json(self) -> dict[str, Any]:
        return {
            "identifier": self.identifier,
            "pod": self.pod,
            "task": self.task,
            "announced": sorted(self.announced),
            "handled": sorted(self.handled),
            "escSeq": self.esc_seq,
            "final": self.final,
        }

    @classmethod
    def from_json(cls, raw: dict[str, Any]) -> IssueState:
        return cls(
            identifier=str(raw["identifier"]),
            pod=str(raw["pod"]),
            task=str(raw["task"]),
            announced=set(map(str, raw["announced"])),
            handled=set(map(str, raw["handled"])),
            esc_seq=int(raw["escSeq"]),
            final=bool(raw["final"]),
        )


class State:
    """The followed issues by Linear id, written whole and renamed into place with mode 0600."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.issues: dict[str, IssueState] = {}

    @classmethod
    def load(cls, path: Path) -> State:
        state = cls(path)
        if not path.exists():
            return state
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            if raw["v"] != VERSION or not isinstance(raw["issues"], dict):
                raise ValueError(f"version {raw['v']!r}")
            state.issues = {k: IssueState.from_json(v) for k, v in raw["issues"].items()}
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise StateError(f"{path} is not a state file of this client: {exc}") from exc
        return state

    def save(self) -> None:
        document = {"v": VERSION, "issues": {k: v.to_json() for k, v in self.issues.items()}}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=self.path.parent, prefix=".state-")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(document, handle, indent=2, sort_keys=True)
            os.chmod(tmp, 0o600)
            os.replace(tmp, self.path)
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise
