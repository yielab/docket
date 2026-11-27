"""The state file: atomic, private, and never replaced by an empty one."""

from __future__ import annotations

import json
import stat
from pathlib import Path

import pytest
from docket_linear.state import IssueState, State, StateError


def test_a_state_round_trips_with_mode_0600(tmp_path: Path) -> None:
    path = tmp_path / "sub" / "state.json"
    state = State.load(path)
    state.issues["i-1"] = IssueState("ENG-7", "pod-a", "task-1")
    state.issues["i-1"].announced.add("task-1/started")
    state.issues["i-1"].handled.add("c-9")
    state.issues["i-1"].esc_seq = 3
    state.save()

    again = State.load(path)

    assert again.issues["i-1"] == state.issues["i-1"]
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert [p.name for p in path.parent.iterdir()] == ["state.json"]


def test_a_missing_file_is_an_empty_state(tmp_path: Path) -> None:
    assert State.load(tmp_path / "none.json").issues == {}


@pytest.mark.parametrize(
    "text", ["not json", "[]", '{"v": 9, "issues": {}}', '{"v": 1, "issues": 3}']
)
def test_a_file_that_is_not_a_state_stops_the_client_and_stays_as_it_was(
    tmp_path: Path, text: str
) -> None:
    path = tmp_path / "state.json"
    path.write_text(text, encoding="utf-8")

    with pytest.raises(StateError):
        State.load(path)

    assert path.read_text(encoding="utf-8") == text


def test_no_secret_field_exists_in_the_file(tmp_path: Path) -> None:
    path = tmp_path / "state.json"
    state = State.load(path)
    state.issues["i-1"] = IssueState("ENG-7", "pod-a", "task-1")
    state.save()

    assert set(json.loads(path.read_text(encoding="utf-8"))["issues"]["i-1"]) == {
        "identifier",
        "pod",
        "task",
        "announced",
        "handled",
        "escSeq",
        "final",
    }
