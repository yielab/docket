"""``GET /escalations`` and ``GET /inbox`` over the real route, for a pause parked by a real run.

The product runs for real in a subprocess: the pod, the sweep, the park, the service and its HTTP
route. Only the model is faked. The escalation's HTTP shape and the inbox are compared with
recorded fixtures (``tests/fixtures/operator-v2/``) once their ids and times are replaced by
placeholders, so a drift in the route, the contract model or the join fails here. The fixtures
were recorded from these scenarios with ``OPERATOR_RECORD_DIR`` set; a mismatch is a change to
look at, not to record.
"""

from __future__ import annotations

import contextlib
import json
import os
import re
import urllib.error
import urllib.request
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import AbstractContextManager
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
from tests.support.e2e import Service, World
from tests.support.model_server import FakeModel, call, say

SUBJECT = "docket.interfaces.http.routes.escalations"

Serve = Callable[[World], AbstractContextManager[Service]]

FIXTURES = Path(__file__).parent.parent / "fixtures" / "operator-v2"
PIPELINE = "name: ask\nsteps:\n  - implement: implementer\n"
ASKS_INPUT = "name: asks\nsteps:\n  - plan: lead\n  - ask:\n      input:\n        from: plan\n"
GATED = "rm -rf build"
QUESTION = {
    "message": "Which cache should the service use?",
    "kind": "decision",
    "options": [
        {"id": "redis", "label": "Redis", "description": "already deployed"},
        {"id": "memcached", "label": "Memcached", "description": "simpler"},
    ],
    "recommendation": {"optionId": "redis", "rationale": "it is already deployed"},
}
_TIME = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}")


def normalized(value: Any, names: dict[str, str]) -> Any:
    """*value* with what differs between two runs replaced by placeholders: every string in
    *names* by its placeholder, every ISO time by ``<time>``."""
    if isinstance(value, dict):
        return {k: normalized(v, names) for k, v in value.items()}
    if isinstance(value, list):
        return [normalized(v, names) for v in value]
    if isinstance(value, str):
        if _TIME.match(value):
            return "<time>"
        for real, placeholder in names.items():
            value = value.replace(real, placeholder)
    return value


def recorded(name: str, actual: Any) -> Any:
    """The fixture ``operator-v2/<name>.json``; with ``OPERATOR_RECORD_DIR`` set, *actual* is
    written there and returned, which is how the fixtures are made from a run."""
    if record := os.environ.get("OPERATOR_RECORD_DIR"):
        Path(record, f"{name}.json").write_text(
            json.dumps(actual, indent=2) + "\n", encoding="utf-8"
        )
        return actual
    return json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))


def check(name: str, view: Any, names: dict[str, str]) -> None:
    """Compare *view*, placeholders in, with the fixture *name*."""
    actual = normalized(view, names)
    assert actual == recorded(name, actual), name


def consult_script(*questions: dict[str, Any]) -> dict[str, list[Any]]:
    """The implementer asks *questions* in one call and then finishes."""
    return {"implementer": [call("consult", "k1", questions=list(questions)), say("done")]}


@dataclass(frozen=True)
class Scenario:
    """What a real run parks: the model's script, the pipeline it runs and the status it ends at."""

    script: dict[str, list[Any]]
    pipeline: str
    status: str


SCENARIOS = {
    # Read by every test that only reads (``shared_parked``).
    "consult": Scenario(consult_script(QUESTION), PIPELINE, "waiting_input"),
    # One world each for the two tests that settle or expire the record.
    "resolves": Scenario(consult_script(QUESTION), PIPELINE, "waiting_input"),
    "expires": Scenario(consult_script(QUESTION), PIPELINE, "waiting_input"),
    "two questions": Scenario(
        consult_script(QUESTION, {**QUESTION, "message": "Which queue should the service use?"}),
        PIPELINE,
        "waiting_input",
    ),
    "approval": Scenario(
        {"implementer": [call("bash", "c1", command=GATED), say("done")]},
        PIPELINE,
        "waiting_approval",
    ),
    "input": Scenario({"lead": [say("the plan")]}, ASKS_INPUT, "waiting_input"),
}


def park(root: Path, model: FakeModel, scenario: Scenario) -> tuple[World, str]:
    """A world whose one task a real run of the scenario's pipeline parks; its task id."""
    w = World(root, model)
    w.make_pod(scenario.pipeline)
    task_id = w.add_task("Add a cache to the service")
    w.docket("run", "--pipeline", str(w.pipeline), "--timeout", "30")
    assert w.task(task_id)["task"]["status"] == scenario.status
    return w, task_id


class Worlds:
    """The parked world of every scenario, built side by side when the first is asked for.

    Each is taken by one test, or by the tests that only read it, from a directory of its own."""

    def __init__(self, root: Path, served: Serve) -> None:
        self.served = served
        self._models: list[FakeModel] = []
        self._pool = ThreadPoolExecutor(max_workers=len(SCENARIOS))
        self._built = {
            name: self._pool.submit(self._build, root / name.replace(" ", "-"), scenario)
            for name, scenario in SCENARIOS.items()
        }

    def _build(self, root: Path, scenario: Scenario) -> tuple[World, str]:
        model = FakeModel(script=scenario.script).start()
        self._models.append(model)
        return park(root, model, scenario)

    def take(self, name: str) -> tuple[World, str]:
        return self._built[name].result()

    @contextlib.contextmanager
    def serving(self, name: str) -> Iterator[tuple[Service, str]]:
        """A service over the task the scenario *name* parked."""
        w, task_id = self.take(name)
        with self.served(w) as service:
            yield service, task_id

    def close(self) -> None:
        self._pool.shutdown(wait=True)
        for model in self._models:
            model.stop()


@pytest.fixture(scope="module")
def worlds(tmp_path_factory: pytest.TempPathFactory, served: Serve) -> Iterator[Worlds]:
    built = Worlds(tmp_path_factory.mktemp("parked"), served)
    try:
        yield built
    finally:
        built.close()


@pytest.fixture(scope="module")
def shared_parked(worlds: Worlds) -> Iterator[tuple[Service, str]]:
    """One service over a parked consult for the tests that only read it."""
    with worlds.serving("consult") as shared:
        yield shared


@pytest.fixture()
def parked(worlds: Worlds) -> Iterator[tuple[Service, str]]:
    """A service over a task parked on a consult, for a test that settles it."""
    with worlds.serving("resolves") as own:
        yield own


def test_the_escalations_route_serves_the_recorded_shape(
    shared_parked: tuple[Service, str],
) -> None:
    service, task_id = shared_parked

    status, body = service.get("/escalations")

    assert status == 200
    (view,) = body["escalations"]
    assert view["task"] == task_id
    check(
        "escalation-consult",
        view,
        {view["id"]: "<escalation-id>", task_id: "<task-id>"},
    )
    assert body["next"] == view["seq"]


def test_a_call_that_asks_several_questions_is_one_escalation_per_question(
    worlds: Worlds,
) -> None:
    with worlds.serving("two questions") as (service, task_id):
        status, body = service.get("/escalations")

        assert status == 200
        views = body["escalations"]
        assert [v["part"] for v in views] == [{"index": 1, "count": 2}, {"index": 2, "count": 2}]
        assert {v["task"] for v in views} == {task_id}
        names = {v["id"]: f"<escalation-id-{n}>" for n, v in enumerate(views, 1)}
        check("escalation-consult-parts", views, {**names, task_id: "<task-id>"})
        _, inbox = service.get("/inbox")
        assert inbox["escalations"] == views
        assert [t["id"] for t in inbox["needsYou"]] == [task_id]


def test_the_inbox_carries_the_same_escalation_and_names_it_on_the_task_that_needs_you(
    shared_parked: tuple[Service, str],
) -> None:
    service, task_id = shared_parked
    _, escalations = service.get("/escalations")

    status, inbox = service.get("/inbox")

    assert status == 200
    assert inbox["escalations"] == escalations["escalations"]
    (waiting,) = inbox["needsYou"]
    assert (waiting["id"], waiting["status"]) == (task_id, "waiting_input")
    (view,) = escalations["escalations"]
    assert waiting["escalation"] == view["id"]
    assert [o["id"] for o in view["options"]][:2] == ["redis", "memcached"]
    assert view["recommendation"]["optionId"] == "redis"
    assert "question" not in waiting
    assert set(inbox) == {"needsYou", "failed", "doneSince", "running", "next", "escalations"}
    check("inbox-consult", inbox, {view["id"]: "<escalation-id>", task_id: "<task-id>"})


def test_a_cursor_pod_and_task_narrow_the_list(shared_parked: tuple[Service, str]) -> None:
    service, task_id = shared_parked
    _, body = service.get("/escalations")
    seq = body["next"]

    assert service.get(f"/escalations?since={seq}")[1] == {"escalations": [], "next": seq}
    assert len(service.get("/escalations?pod=e2e")[1]["escalations"]) == 1
    assert service.get("/escalations?pod=other")[1]["escalations"] == []
    assert len(service.get(f"/escalations?task={task_id}")[1]["escalations"]) == 1
    assert service.get("/escalations?task=task-nope")[1]["escalations"] == []


@pytest.mark.parametrize("since", ["abc", "-1", "1.5"])
def test_a_cursor_that_is_not_a_sequence_number_is_refused(
    shared_parked: tuple[Service, str], since: str
) -> None:
    status, body = shared_parked[0].get(f"/escalations?since={since}")

    assert status == 400 and body["ok"] is False


def test_the_route_needs_the_bearer_token(shared_parked: tuple[Service, str]) -> None:
    service, _ = shared_parked

    with pytest.raises(urllib.error.HTTPError) as refused:
        urllib.request.urlopen(service.url + "/escalations", timeout=10)

    assert refused.value.code == 401


def test_a_parked_approval_is_served_with_no_token_anywhere(worlds: Worlds) -> None:
    with worlds.serving("approval") as (service, task_id):
        _, body = service.get("/escalations")
        (view,) = body["escalations"]
        _, inbox = service.get("/inbox")

        assert (view["kind"], view["state"]) == ("approval", "pending")
        assert GATED in view["prompt"]
        (waiting,) = inbox["needsYou"]
        assert waiting["escalation"] == view["id"]
        assert not re.search(r"apr[-_][0-9A-Za-z-]+", json.dumps([body, inbox]))
        names = {view["id"]: "<escalation-id>", task_id: "<task-id>"}
        check("escalation-approval", view, names)
        check("inbox-approval", inbox, names)


def test_a_parked_input_is_served_as_an_escalation_the_task_names(worlds: Worlds) -> None:
    with worlds.serving("input") as (service, task_id):
        _, body = service.get("/escalations")
        (view,) = body["escalations"]
        _, inbox = service.get("/inbox")

        assert (view["kind"], view["state"]) == ("input", "pending")
        (waiting,) = inbox["needsYou"]
        assert waiting["escalation"] == view["id"]
        names = {view["id"]: "<escalation-id>", task_id: "<task-id>"}
        check("escalation-input", view, names)
        check("inbox-input", inbox, names)


def test_a_cursor_sees_a_record_that_resolves_after_it_was_read(
    parked: tuple[Service, str],
) -> None:
    service, _ = parked
    _, body = service.get("/escalations?since=0")
    (pending,) = body["escalations"]
    cursor = body["next"]

    status, _ = service.post(f"/escalations/{pending['id']}", {"optionId": "redis"})
    _, after = service.get(f"/escalations?since={cursor}")

    assert status == 200
    (settled,) = after["escalations"]
    assert (settled["id"], settled["state"]) == (pending["id"], "resolved")
    assert settled["seq"] > cursor and after["next"] == settled["seq"]
    assert service.get(f"/escalations?since={after['next']}")[1]["escalations"] == []


def test_a_cursor_sees_a_record_that_expires_after_it_was_read(worlds: Worlds) -> None:
    w, _ = worlds.take("expires")
    with worlds.served(w) as service:
        _, body = service.get("/escalations?since=0")
        (pending,) = body["escalations"]
        cursor = body["next"]

    w.env["DOCKET_CLOCK_OFFSET_S"] = str(10 * 86400)
    with worlds.served(w) as service:
        w.wait_for(
            lambda: service.get(f"/escalations?since={cursor}")[1]["escalations"],
            what="the question to expire",
        )
        _, after = service.get(f"/escalations?since={cursor}")

    (settled,) = after["escalations"]
    assert (settled["id"], settled["state"]) == (pending["id"], "expired")
    assert settled["seq"] > cursor and after["next"] == settled["seq"]
