"""The produce recipe: a deliverable from a brief, every requirement answered from a source.

The whole product runs for real as ``python -m docket`` subprocesses; only the model is faked. The
pod is a ``routine`` one on a working directory with the shipped recipe applied: the Analyst lists
the requirements, the Writer drafts, a ``check`` step with no model finds a requirement without an
answer and a source, the Reviewer approves, and a person accepts through an ``input`` step.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

from docket.kernel.templates import RECIPES_DIR
from tests.support.e2e import World
from tests.support.e2e_workdir import workdir_pod
from tests.support.model_server import FakeModel, Reply, call, say

RECIPE = RECIPES_DIR / "produce"
_REFS = ("R1", "R2", "R3")
_TEXT = {
    "R1": "State the refund window",
    "R2": "Name the support hours",
    "R3": "Describe the data retention period",
}
_ANSWER = {
    "R1": "Refunds are accepted for 30 days.",
    "R2": "Support answers on weekdays, 9 to 17.",
    "R3": "The library holds nothing on retention.",
}
_SOURCE = {"R1": "library/policy.md#Refunds", "R2": "library/support.md:3", "R3": "none"}


def _list() -> list[Reply]:
    adds = [call("rec__requirements__add", f"a{r}", ref=r, text=_TEXT[r]) for r in _REFS]
    return [*adds, say("Listed R1, R2 and R3.")]


def _answer(ref: str, call_id: str) -> Reply:
    values = {"answer": _ANSWER[ref], "source": _SOURCE[ref]}
    return call("rec__requirements__update", call_id, match={"ref": ref}, values=values)


def _draft(refs: tuple[str, ...], tag: str) -> list[Reply]:
    body = "".join(f"## {r}\n{_ANSWER[r]}\n\n" for r in _REFS)
    writes = [call("write", f"w{tag}", path="deliverable.md", content=body)]
    return [*writes, *(_answer(r, f"u{tag}{r}") for r in refs), say("Drafted.")]


def _drain(w: World) -> None:
    """Run the pod's queue; a task that fails or parks exits non-zero, which a test reads on the task."""
    w.docket("run", "--pod", w.pod, "--timeout", "60", check=False)


def _state_of(w: World, task_id: str) -> str:
    return str(w.task(task_id)["task"]["status"])


def _steps(w: World, task_id: str) -> list[str]:
    """The step ids of the task's hops, in order."""
    return [str(h["stepId"]) for h in w.stored_task(task_id)["hops"]]


def _pod(world: Callable[..., World], model: FakeModel) -> tuple[World, Path]:
    w, work_dir = workdir_pod(world, model)
    w.docket("pod", "update", str(RECIPE), "--pod", w.pod)
    return w, work_dir


def _rows(w: World) -> dict[str, dict[str, Any]]:
    shown = w.docket("pod", "records", "requirements", "--pod", w.pod, "--json").json()
    assert isinstance(shown, dict)
    return {r["ref"]: r for r in shown["rows"]}


def test_a_requirement_left_unanswered_goes_back_to_draft_once_and_then_fails_the_task(
    world: Callable[..., World], fake_model: Callable[..., FakeModel]
) -> None:
    model = fake_model(
        script={
            "analyst": _list(),
            "writer": [*_draft(("R1", "R2"), "1"), say("I have nothing more to add.")],
        }
    )
    w, work_dir = _pod(world, model)
    task_id = w.add_task("Draft the answer sheet from brief.md and the library folder")

    _drain(w)

    stored = w.stored_task(task_id)
    assert stored["status"] == "failed"
    assert "routing budget" in stored["reason"] and "covered" in stored["reason"]
    sent_back = next(
        r for r in model.by_role("writer") if "GATE FAILED: covered" in r.last_user_text
    )
    assert "ref=R3" in sent_back.last_user_text
    assert "ref=R1" not in sent_back.last_user_text and "ref=R2" not in sent_back.last_user_text
    assert _steps(w, task_id).count("draft") == 2 and not model.by_role("reviewer")
    assert (work_dir / "deliverable.md").is_file()
    rows = _rows(w)
    assert rows["R3"]["answer"] is None and rows["R1"]["source"] == _SOURCE["R1"]
    assert not [h for h in stored["hops"] if h.get("stepId") == "covered" and h.get("member")]


def test_full_coverage_reaches_review_parks_at_accept_and_a_persons_acceptance_ends_it_done(
    world: Callable[..., World], fake_model: Callable[..., FakeModel]
) -> None:
    model = fake_model(
        script={
            "analyst": _list(),
            "writer": _draft(_REFS, "1"),
            "reviewer": [
                call("read", "r1", path="deliverable.md"),
                say("APPROVE: each answer says what its source says."),
            ],
        }
    )
    w, work_dir = _pod(world, model)
    task_id = w.add_task("Draft the answer sheet from brief.md and the library folder")

    _drain(w)

    assert _state_of(w, task_id) == "waiting_input", w.task(task_id)
    assert _steps(w, task_id) == ["list", "draft", "covered", "review"]
    assert "rec__requirements__add" in model.by_role("analyst")[0].tools
    reviewer_tools = model.by_role("reviewer")[0].tools
    assert "rec__query" in reviewer_tools and not any("__update" in t for t in reviewer_tools)
    assert not any(t in reviewer_tools for t in ("write", "edit", "bash"))
    rows = _rows(w)
    assert {ref: rows[ref]["source"] for ref in _REFS} == _SOURCE
    assert {ref: rows[ref]["answer"] for ref in _REFS} == _ANSWER
    assert (work_dir / "deliverable.md").read_text(encoding="utf-8").count("## R") == 3

    w.docket("task", "answer", task_id, "Accepted, thank you.", "--pod", w.pod)
    _drain(w)

    assert _state_of(w, task_id) == "done", w.task(task_id)
    assert _steps(w, task_id) == ["list", "draft", "covered", "review", "accept"]


def test_a_person_who_declines_sends_it_back_to_draft_once_and_the_second_acceptance_ends_it(
    world: Callable[..., World], fake_model: Callable[..., FakeModel]
) -> None:
    model = fake_model(
        script={
            "analyst": _list(),
            "writer": [*_draft(_REFS, "1"), say("Redrafted with the person's changes.")],
            "reviewer": [say("APPROVE"), say("APPROVE")],
        }
    )
    w, _ = _pod(world, model)
    task_id = w.add_task("Draft the answer sheet from brief.md and the library folder")

    _drain(w)
    assert _state_of(w, task_id) == "waiting_input", w.task(task_id)
    w.docket("task", "answer", task_id, "--decline", "--pod", w.pod)
    _drain(w)

    assert _state_of(w, task_id) == "waiting_input", w.task(task_id)
    assert _steps(w, task_id) == [
        "list",
        "draft",
        "covered",
        "review",
        "accept",
        "draft",
        "covered",
        "review",
    ]
    w.docket("task", "answer", task_id, "Accepted.", "--pod", w.pod)
    _drain(w)

    assert _state_of(w, task_id) == "done", w.task(task_id)
