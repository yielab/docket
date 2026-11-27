"""The entry point: one poll from a file, and the refusals that stop it before it writes."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest
from docket_linear.cli import main
from rig import LISTED, Rig

MakeRig = Callable[..., Rig]


def configure(rig: Rig, monkeypatch: pytest.MonkeyPatch, extra: str = "") -> Path:
    monkeypatch.setenv("LINEAR_KEY", rig.linear.key)
    monkeypatch.setenv("DOCKET_TOKEN", rig.docket.token)
    path = rig.state_path.parent / "linear.toml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f"""
trigger_label = "docket"
listed_users = ["{LISTED}"]
state_file = "state.json"
{extra}
[teams]
ENG = "pod-a"

[linear]
url = "{rig.linear.url}"
api_key_env = "LINEAR_KEY"

[docket]
url = "{rig.docket.url}"
token_env = "DOCKET_TOKEN"
""",
        encoding="utf-8",
    )
    return path


def test_one_poll_from_a_file_hands_the_issue_over_and_exits_zero(
    make_rig: MakeRig, monkeypatch: pytest.MonkeyPatch
) -> None:
    rig = make_rig()
    issue = rig.linear.add_issue("ENG-1", "t")
    rig.linear.say(issue, LISTED, "/start")

    code = main(["--config", str(configure(rig, monkeypatch)), "--once"])

    assert code == 0 and list(rig.docket.tasks) == ["task-1"]
    assert rig.state_path.exists()


def test_a_poll_that_met_an_error_exits_one(
    make_rig: MakeRig, monkeypatch: pytest.MonkeyPatch
) -> None:
    rig = make_rig()
    issue = rig.linear.add_issue("ENG-1", "t")
    rig.linear.say(issue, LISTED, "/start")
    rig.docket.fail_next("POST /tasks/pod-a", 503)

    assert main(["--config", str(configure(rig, monkeypatch)), "--once"]) == 1


def test_an_old_docket_or_a_bad_file_stops_it_before_anything_is_written(
    make_rig: MakeRig, monkeypatch: pytest.MonkeyPatch
) -> None:
    rig = make_rig()
    issue = rig.linear.add_issue("ENG-1", "t")
    rig.linear.say(issue, LISTED, "/start")
    rig.docket.api_version = "5"
    path = configure(rig, monkeypatch)

    assert main(["--config", str(path), "--once"]) == 2
    assert main(["--config", str(configure(rig, monkeypatch, 'api_key = "x"')), "--once"]) == 2
    assert rig.linear.requests == [] and not rig.state_path.exists()
