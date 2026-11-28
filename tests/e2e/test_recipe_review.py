"""The ``review`` recipe: every item judged against every criterion, a sample to a person.

The whole product runs for real as ``python -m docket`` subprocesses; only the model is faked. The
pod is a ``routine`` one on a working directory with the recipe applied: ``judge -> covered ->
sample -> apply -> report``, where ``covered`` is a records check and ``sample`` parks the task
until a person answers.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from docket.kernel.templates import RECIPES_DIR
from tests.support import e2e_oracles as oracles
from tests.support.e2e import World
from tests.support.e2e_workdir import workdir_pod
from tests.support.model_server import FakeModel, Reply, call, say

_ITEMS = ("a.txt", "b.txt")
_CRITERIA = ("C1", "C2")
_QUOTE = {"a.txt": "Either party may end it on 30 days notice.", "b.txt": "Fees are fixed."}


def _judge(*, skip: tuple[str, str] | None = None, extra: list[Reply] | None = None) -> list[Reply]:
    """One analyst pass: the criteria, the items, then a finding for every cell but *skip*."""
    replies = [
        call("rec__criteria__add", f"c-{c}", criterion=c, text=f"criterion {c}") for c in _CRITERIA
    ]
    replies += [call("rec__items__add", f"i-{i}", item=i, source=i) for i in _ITEMS]
    for item in _ITEMS:
        for criterion in _CRITERIA:
            if (item, criterion) == skip:
                continue
            replies.append(
                call(
                    "rec__findings__add",
                    f"f-{item}-{criterion}",
                    cell=f"{item}/{criterion}",
                    item=item,
                    criterion=criterion,
                    verdict="fails" if (item, criterion) == ("b.txt", "C1") else "meets",
                    reason="The words say so.",
                    quote=_QUOTE[item],
                )
            )
    return [*replies, *(extra or []), say("2 items, 2 criteria")]


def _the_recipe(w: World) -> None:
    w.docket("pod", "update", str(RECIPES_DIR / "review"), "--pod", w.pod)


def _run_the_queue(w: World) -> None:
    w.docket("run", "--pod", w.pod, "--timeout", "60", check=False)


def _rows(w: World, sql: str) -> list[dict[str, Any]]:
    shown = w.docket("pod", "records", "findings", "--sql", sql, "--pod", w.pod, "--json").json()
    return [
        dict(zip(shown["columns"], row, strict=True)) if isinstance(row, list) else row
        for row in shown["rows"]
    ]


def test_a_cell_nobody_judged_goes_back_to_the_judge_once_and_then_fails_the_task(
    world: Callable[..., World], fake_model: Callable[..., FakeModel]
) -> None:
    model = fake_model(
        script={"analyst": [*_judge(skip=("b.txt", "C2")), say("nothing more to add")]}
    )
    w, _ = workdir_pod(world, model)
    _the_recipe(w)
    task_id = w.add_task("Review a.txt and b.txt against checklist.md")

    _run_the_queue(w)

    stored = w.stored_task(task_id)
    assert stored["status"] == "failed"
    assert "routing budget" in stored["reason"] and "covered" in stored["reason"]
    sent_back = next(
        r for r in model.by_role("analyst") if "GATE FAILED: covered" in r.last_user_text
    )
    assert "no finding for this cell" in sent_back.last_user_text
    assert "item=b.txt" in sent_back.last_user_text and "criterion=C2" in sent_back.last_user_text
    assert "item=a.txt" not in sent_back.last_user_text
    skeleton = [
        (e, s)
        for (e, _r, s) in oracles.trace_skeleton(w, w.pod, task_id)
        if e in ("hop_started", "command_step", "route_taken")
    ]
    assert skeleton == [
        ("hop_started", "judge"),
        ("command_step", "covered"),
        ("route_taken", "fail>judge"),
        ("hop_started", "judge"),
        ("command_step", "covered"),
        ("route_taken", "fail>judge"),
    ]
    assert not model.by_role("lead") and not model.by_role("writer")


def test_full_coverage_parks_at_the_sample_and_a_persons_correction_reaches_the_row(
    world: Callable[..., World], fake_model: Callable[..., FakeModel]
) -> None:
    correction = "b.txt/C1: meets | The fee clause has a cap. | Fees are fixed, with a cap of 5%."
    model = fake_model(
        script={
            "analyst": _judge(),
            "lead": [
                call(
                    "rec__findings__update",
                    "u-1",
                    match={"cell": "b.txt/C1"},
                    values={
                        "verdict": "meets",
                        "reason": "The fee clause has a cap.",
                        "quote": "Fees are fixed, with a cap of 5%.",
                        "corrected": True,
                    },
                ),
                say("changed b.txt/C1"),
            ],
            "writer": [say("report.md is written")],
        }
    )
    w, _ = workdir_pod(world, model)
    _the_recipe(w)
    task_id = w.add_task("Review a.txt and b.txt against checklist.md")

    _run_the_queue(w)

    assert w.task(task_id)["task"]["status"] == "waiting_input"
    assert not model.by_role("lead") and not model.by_role("writer")
    asked = w.docket("inbox", "--peek", "--json").json()["escalations"]
    assert [e["task"] for e in asked] == [task_id]

    w.docket("task", "answer", task_id, correction, "--pod", w.pod)
    _run_the_queue(w)

    assert w.task(task_id)["task"]["status"] == "done"
    apply_request = model.by_role("lead")[0]
    assert correction in apply_request.last_user_text
    assert "## Operator answers" in apply_request.last_user_text
    assert len(model.by_role("writer")) == 1
    row = _rows(w, "SELECT cell, verdict, quote, corrected FROM findings WHERE cell = 'b.txt/C1'")
    assert len(row) == 1
    assert (row[0]["verdict"], row[0]["quote"]) == ("meets", "Fees are fixed, with a cap of 5%.")
    assert row[0]["corrected"] in (1, True)
    steps = [
        s
        for (e, _r, s) in oracles.trace_skeleton(w, w.pod, task_id)
        if e in ("hop_started", "command_step")
    ]
    assert steps == ["judge", "covered", "apply", "report"]
