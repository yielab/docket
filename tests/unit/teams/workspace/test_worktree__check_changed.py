"""The pieces of the changed-check park: commands that count as checks, results, group failures."""

from __future__ import annotations

import pytest
from tests.support.fakes import FakeGit

from docket.teams.workspace import worktree as _worktree

SUBJECT = "docket.teams.workspace.worktree"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("short", "short"),
        ("x" * 72, "x" * 72),
        ("word " * 20, ("word " * 14).rstrip()),
        ("a" * 80, "a" * 72),
        (("b" * 71) + " tail words", "b" * 71),
        (("c" * 60) + " " + ("d" * 40), "c" * 60),
    ],
)
def test_a_commit_subject_is_cut_at_a_word_boundary(text: str, expected: str) -> None:
    assert _worktree._cut_at_word(text, 72) == expected


_PROFILE_FIRST = "You are a careful engineer.\n\nAdd the export button"


def _pinned_message(fake_git: FakeGit, description: str, objective: str | None) -> str:
    messages: list[str] = []

    def commit_all(cwd: str, message: str) -> str:
        messages.append(message)
        return "a" * 40

    fake_git.git_commit_all = commit_all
    _worktree._pin_hop_tree(
        "/wt", "t1", description, "implementer", objective=objective, in_worktree=True
    )
    (message,) = messages
    return message


def test_a_pinned_commit_takes_its_subject_from_the_objective(fake_git: FakeGit) -> None:
    message = _pinned_message(fake_git, _PROFILE_FIRST, "Add the export button")

    assert message == "Add the export button\n\ndocket task t1, implementer hop"


def test_a_pinned_commit_without_an_objective_takes_the_first_description_line(
    fake_git: FakeGit,
) -> None:
    message = _pinned_message(fake_git, _PROFILE_FIRST, None)

    assert message.split("\n", 1)[0] == "You are a careful engineer."


def test_a_blank_objective_falls_back_to_the_description(fake_git: FakeGit) -> None:
    message = _pinned_message(fake_git, _PROFILE_FIRST, "  \n ")

    assert message.split("\n", 1)[0] == "You are a careful engineer."


def test_an_objective_of_a_hundred_characters_is_cut_at_a_word(fake_git: FakeGit) -> None:
    objective = " ".join(["export"] * 14 + ["ab"])
    assert len(objective) == 100

    subject = _pinned_message(fake_git, "profile", objective).split("\n", 1)[0]

    assert subject == " ".join(["export"] * 10)
    assert len(subject) <= 72


def test_only_the_first_line_of_an_objective_is_the_subject(fake_git: FakeGit) -> None:
    subject = _pinned_message(fake_git, "profile", "Add it\nwith detail").split("\n", 1)[0]

    assert subject == "Add it"
