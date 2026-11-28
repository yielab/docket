"""A pipeline step that checks the pod's records with a query that must return no row.

The whole product runs for real as ``python -m docket`` subprocesses; only the model is faked. The
pod is a ``routine`` one on a working directory, with one record set and the pipeline
``capture -> complete -> report``, where ``complete`` is a ``check`` step.
"""

from __future__ import annotations

import shutil
from collections.abc import Callable
from pathlib import Path
from typing import Any

from tests.support import e2e_oracles as oracles
from tests.support.e2e import World
from tests.support.e2e_workdir import workdir_pod
from tests.support.model_server import FakeModel, Reply, call, say

_ENTRIES = """\
kind: records
name: entries
description: Rows read off the invoices.
key: ref
columns:
  - {name: ref, type: string, required: true}
  - {name: amount, type: number}
"""
_QUERY = "SELECT ref FROM entries WHERE amount IS NULL"
_PIPELINE = f"""name: capture-check-report
steps:
  - capture: analyst
  - complete:
      check: "{_QUERY}"
      message: entries with no amount
      on: {{fail: {{goto: capture, max: 1}}}}
  - report: writer
"""


def _recipe(w: World, pipeline: str = _PIPELINE) -> Path:
    directory = w.root / "check-recipe"
    shutil.rmtree(directory, ignore_errors=True)
    (directory / "records").mkdir(parents=True)
    (directory / "pod.yaml").write_text("kind: pod\nname: checked\n", encoding="utf-8")
    (directory / "records" / "entries.yaml").write_text(_ENTRIES, encoding="utf-8")
    (directory / "pipeline.yaml").write_text(pipeline, encoding="utf-8")
    return directory


def _capture(*amounts: float | None, prefix: str = "inv") -> list[Reply]:
    replies: list[Reply] = []
    for n, amount in enumerate(amounts):
        values: dict[str, Any] = {"ref": f"{prefix}-{n}"} | ({"amount": amount} if amount else {})
        replies.append(call("rec__entries__add", f"{prefix}{n}", **values))
    return [*replies, say("captured")]


def _run(w: World) -> None:
    """Run the pod's queue; a task that fails exits 1, which a test asserts on the task itself."""
    w.docket("run", "--pod", w.pod, "--timeout", "60", check=False)


def _check_hop(w: World, task_id: str) -> dict[str, Any]:
    hops = [h for h in w.stored_task(task_id)["hops"] if h.get("stepId") == "complete"]
    assert hops, w.stored_task(task_id)["hops"]
    return hops[0]


def test_a_row_without_its_amount_sends_the_task_back_once_with_the_row_and_then_fails(
    world: Callable[..., World], fake_model: Callable[..., FakeModel]
) -> None:
    model = fake_model(script={"analyst": [*_capture(10.0, None), say("captured again")]})
    w, _ = workdir_pod(world, model)
    w.docket("pod", "update", str(_recipe(w)), "--pod", w.pod)
    task_id = w.add_task("Capture the invoices")

    _run(w)

    stored = w.stored_task(task_id)
    assert stored["status"] == "failed"
    assert "routing budget" in stored["reason"] and "complete" in stored["reason"]
    assert [
        (e, r, s)
        for (e, r, s) in oracles.trace_skeleton(w, w.pod, task_id)
        if e in ("hop_started", "command_step", "route_taken")
    ] == [
        ("hop_started", "analyst", "capture"),
        ("command_step", "complete", "complete"),
        ("route_taken", "complete", "fail>capture"),
        ("hop_started", "analyst", "capture"),
        ("command_step", "complete", "complete"),
        ("route_taken", "complete", "fail>capture"),
    ]
    sent_back = next(
        r for r in model.by_role("analyst") if "GATE FAILED: complete" in r.last_user_text
    )
    assert "entries with no amount" in sent_back.last_user_text
    assert "ref=inv-1" in sent_back.last_user_text
    assert "ref=inv-0" not in sent_back.last_user_text
    assert not model.by_role("writer")


def test_every_row_complete_reaches_the_report_and_the_check_hop_has_no_model_or_tokens(
    world: Callable[..., World], fake_model: Callable[..., FakeModel]
) -> None:
    model = fake_model(
        script={"analyst": _capture(10.0, 20.0), "writer": [say("report written")]},
    )
    w, _ = workdir_pod(world, model)
    w.docket("pod", "update", str(_recipe(w)), "--pod", w.pod)
    task_id = w.add_task("Capture the invoices")

    _run(w)

    assert w.stored_task(task_id)["status"] == "done"
    assert len(model.by_role("writer")) == 1
    hop = _check_hop(w, task_id)
    assert hop["ok"] is True and hop["member"] == ""
    assert not hop.get("model") and not hop.get("usage")
    assert hop["verify"]["exitCode"] == 0 and hop["verify"]["cmd"] == _QUERY


def test_a_check_naming_the_task_judges_only_the_rows_that_task_wrote(
    world: Callable[..., World], fake_model: Callable[..., FakeModel]
) -> None:
    model = fake_model(
        script={
            "analyst": [*_capture(10.0, None, prefix="a"), *_capture(20.0, prefix="b")],
            "writer": [say("report written")],
        }
    )
    w, _ = workdir_pod(world, model)
    scoped = "SELECT ref FROM entries WHERE _task = :task AND amount IS NULL"
    pipeline = _PIPELINE.replace(_QUERY, scoped).replace(
        "      on: {fail: {goto: capture, max: 1}}\n", ""
    )
    w.docket("pod", "update", str(_recipe(w, pipeline)), "--pod", w.pod)
    first = w.add_task("Capture the first invoices")
    second = w.add_task("Capture the second invoices")

    _run(w)

    assert w.stored_task(first)["status"] == "failed"
    assert "complete" in w.stored_task(first)["reason"]
    assert w.stored_task(second)["status"] == "done"
    hop = _check_hop(w, second)
    assert hop["ok"] is True and hop["member"] == "" and not hop.get("usage")
    assert len(model.by_role("writer")) == 1


def test_pod_update_refuses_a_write_two_statements_and_a_pod_with_no_record_set(
    world: Callable[..., World], fake_model: Callable[..., FakeModel]
) -> None:
    w, _ = workdir_pod(world, fake_model(script={}))
    update = _PIPELINE.replace(_QUERY, "UPDATE entries SET amount = 1")
    two = _PIPELINE.replace(_QUERY, "SELECT 1; SELECT 2")
    other = _PIPELINE.replace(_QUERY, "SELECT ref FROM entries WHERE _task = :pod")
    for pipeline, reason in (
        (update, "must be one SELECT"),
        (two, "one statement"),
        (other, "the parameter :pod"),
    ):
        refused = w.docket("pod", "update", str(_recipe(w, pipeline)), "--pod", w.pod, check=False)
        text = refused.out + refused.err
        assert refused.code != 0, text
        assert "step 'complete'" in text and reason in text, text

    bare = _recipe(w)
    (bare / "records" / "entries.yaml").unlink()
    refused = w.docket("pod", "update", str(bare), "--pod", w.pod, check=False)
    text = refused.out + refused.err
    assert refused.code != 0 and "step 'complete'" in text, text
    assert "declares no record set" in text, text


def test_a_query_the_store_refuses_fails_the_task_naming_the_error_and_takes_no_route(
    world: Callable[..., World], fake_model: Callable[..., FakeModel]
) -> None:
    model = fake_model(script={"analyst": _capture(10.0)})
    w, _ = workdir_pod(world, model)
    broken = _PIPELINE.replace(_QUERY, "SELECT ref FROM nowhere")
    w.docket("pod", "update", str(_recipe(w, broken)), "--pod", w.pod)
    task_id = w.add_task("Capture the invoices")

    _run(w)

    stored = w.stored_task(task_id)
    assert stored["status"] == "failed"
    assert "could not run its query" in stored["reason"] and "no such table" in stored["reason"]
    assert len(model.by_role("analyst")) == 2 and not model.by_role("writer")
