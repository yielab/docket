"""A team plans in Linear: an issue becomes a task, the model's question a comment, the answer a reply.

The service runs as ``docket start`` and the Linear client is the real package, run as a process
once per poll against a fake Linear server (nothing here touched a real workspace). Everything
the client does reaches docket over HTTP: the task from the issue, the answer from a listed
user's comment. A stranger's commands change nothing. Only the model is faked.
"""

from __future__ import annotations

import os
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

from tests.support import e2e_oracles as oracles
from tests.support.e2e import Service, World
from tests.support.linear_fake import FakeIssue, FakeLinear
from tests.support.model_server import FakeModel, call, say, write_file

PIPELINE = """name: from-linear
steps:
  - implement: implementer
"""
CACHE_QUESTION = {
    "message": "Which cache should the service use?",
    "kind": "decision",
    "options": [
        {"id": "redis", "label": "Redis", "description": "already deployed"},
        {"id": "memcached", "label": "Memcached", "description": "simpler"},
    ],
    "recommendation": {"optionId": "redis", "rationale": "it is already deployed"},
}
LISTED = "linear-user-listed"
STRANGER = "linear-user-stranger"
PACKAGE_SRC = Path(__file__).resolve().parents[2] / "packages" / "docket-linear" / "src"


def _write_config(w: World, linear: FakeLinear) -> Path:
    config = w.root / "linear.toml"
    config.write_text(
        f"""
trigger_label = "docket"
listed_users = ["{LISTED}"]
privacy = "actions"
state_file = "linear-state.json"

[teams]
ENG = "{w.pod}"

[linear]
url = "{linear.url}"
api_key_env = "LINEAR_API_KEY"

[docket]
url = "http://127.0.0.1:{{port}}"
token_env = "DOCKET_TOKEN"
""",
        encoding="utf-8",
    )
    return config


def _poll(w: World, svc: Service, linear: FakeLinear, config: Path) -> None:
    """One poll of the client, as a process; it must exit zero."""
    text = config.read_text(encoding="utf-8").replace("{port}", str(svc.port))
    live = w.root / "linear-live.toml"
    live.write_text(text, encoding="utf-8")
    env = {
        **os.environ,
        "PYTHONPATH": str(PACKAGE_SRC),
        "LINEAR_API_KEY": linear.key,
        "DOCKET_TOKEN": svc.token,
    }
    done = subprocess.run(
        [sys.executable, "-m", "docket_linear", "--config", str(live), "--once"],
        cwd=w.root,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert done.returncode == 0, f"the client failed:\n{done.stderr}"


def _status(w: World, svc: Service, task_id: str) -> str:
    status, shown = svc.get(f"/tasks/{w.pod}/{task_id}")
    return str(shown["status"]) if status == 200 else ""


def _wait_status(w: World, svc: Service, task_id: str, wanted: str) -> dict[str, Any]:
    w.wait_for(lambda: _status(w, svc, task_id) == wanted, 40, f"the task to be {wanted}")
    _, shown = svc.get(f"/tasks/{w.pod}/{task_id}")
    assert isinstance(shown, dict)
    return shown


def _wait_comment(
    w: World, svc: Service, linear: FakeLinear, config: Path, issue: FakeIssue, needle: str
) -> str:
    """Poll until the client has written a comment holding *needle*; that comment."""

    def written() -> str:
        _poll(w, svc, linear, config)
        return next((c for c in linear.own_comments(issue) if needle in c), "")

    found = ""

    def once() -> bool:
        nonlocal found
        found = written()
        return bool(found)

    w.wait_for(once, 40, f"a comment holding {needle!r}")
    return found


def test_an_issue_becomes_a_task_its_question_a_comment_and_a_listed_answer_finishes_it(
    world: Callable[..., World], fake_model: Callable[..., FakeModel]
) -> None:
    model = fake_model(
        script={
            "implementer": [
                call("consult", "k1", questions=[CACHE_QUESTION]),
                write_file("cache.txt", "redis\n"),
                say("Wrote the service against Redis."),
            ]
        }
    )
    w = world(model)
    w.make_pod(PIPELINE)
    w.docket("pod", "set", "pipeline", str(w.pipeline))
    head_before = w.head()

    with FakeLinear() as linear, w.service() as svc:
        config = _write_config(w, linear)
        issue = linear.add_issue(
            "ENG-7", "Add a cache", "Cache the lookups.\n\n## Done when\ncache.txt exists"
        )
        linear.say(issue, STRANGER, "/start")
        _poll(w, svc, linear, config)
        assert svc.get(f"/tasks/{w.pod}")[1] == {"tasks": []}

        linear.say(issue, LISTED, "/start")
        started = _wait_comment(w, svc, linear, config, issue, "started in pod")
        _, listed = svc.get(f"/tasks/{w.pod}")
        (task,) = listed["tasks"]
        task_id = str(task["id"])
        assert task["externalRef"] == "ENG-7" and task_id in started
        assert task["task"] == {
            "objective": "Add a cache",
            "doneWhen": "cache.txt exists",
        }
        statuses = ["pending"]

        parked = _wait_status(w, svc, task_id, "waiting_input")
        statuses.append(parked["status"])
        question = _wait_comment(
            w, svc, linear, config, issue, "Which cache should the service use?"
        )
        assert "1. Redis" in question and "2. Memcached" in question
        assert task_id in question and str(w.repo) not in question

        linear.say(issue, STRANGER, "/answer 2")
        linear.say(issue, STRANGER, "/stop")
        _poll(w, svc, linear, config)
        assert _status(w, svc, task_id) == "waiting_input"

        linear.say(issue, LISTED, "/answer 1")
        final = _wait_comment(w, svc, linear, config, issue, "finished (done)")
        done = _wait_status(w, svc, task_id, "done")
        statuses.append(done["status"])
        _, resolved = svc.get(f"/escalations/{parked['escalations'][-1]}")
        comments = linear.own_comments(issue)

    assert (resolved["state"], resolved["resolution"]["by"]) == ("resolved", f"linear:{LISTED}")
    assert (
        resolved["resolution"]["optionId"] == "redis"
        and resolved["resolution"]["channel"] == "http"
    )
    assert task_id in final and done["worktree"]["branch"] in final
    assert "implementer: ok" in final
    assert len(comments) == 3 and comments[-1] == final
    assert (w.repo / "cache.txt").exists() is False
    assert model.by_role("implementer")[1].tool_result("k1") is not None
    oracles.assert_checkout_untouched(w, head_before)
    oracles.assert_sentinel_untouched(w)
    oracles.assert_transitions_legal(statuses)
    oracles.assert_log_verifies(w)
