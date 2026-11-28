"""The reconcile recipe: a routine pod loads two exports, finds the differences with a query and has
each explained; a check with no model refuses a difference left out or invented.

The whole product runs for real as ``python -m docket`` subprocesses; only the model is faked.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import yaml

from docket.kernel.templates import RECIPES_DIR
from tests.support import e2e_oracles as oracles
from tests.support.e2e import World
from tests.support.e2e_workdir import workdir_pod
from tests.support.model_server import FakeModel, Reply, call, say

RECIPE = RECIPES_DIR / "reconcile"
_TASK = (
    "Reconcile first.csv (side_a, whole units with two decimals) against second.csv "
    "(side_b, smallest unit)"
)
_A = {"1": "12.50", "2": "1.00", "3": "3.00", "4": "9.99"}
_B = {"1": "1250", "2": "150", "9": "77", "4": "999"}
_TWO = ("2", "amount_differs", 100, 150, "first.csv says 1.00, second.csv says 150")
_ONLY_A = ("3", "only_a", 300, None, "second.csv has no line 3")
_ONLY_B = ("9", "only_b", None, 77, "first.csv has no line 9")


def _instruction_sql(step: str, first_word: str = "WITH cur AS") -> list[str]:
    document = yaml.safe_load((RECIPE / "pipelines" / "reconcile.yaml").read_text("utf-8"))
    text = next(s["instructions"] for s in document["steps"] if next(iter(s)) == step)
    return [line for line in text.splitlines() if line.startswith(first_word)]


def _load() -> list[Reply]:
    replies: list[Reply] = []
    for name, rows in (("side_a", _A), ("side_b", _B)):
        for ref, written in rows.items():
            replies.append(
                call(
                    f"rec__{name}__add",
                    f"{name}-{ref}",
                    ref=ref,
                    amount=int(written.replace(".", "")),
                    as_written=written,
                    label=f"line {ref}",
                )
            )
    return [*replies, say("Added 4 rows to side_a and 4 to side_b.")]


def _record(*differences: tuple[str, str, int | None, int | None, str]) -> list[Reply]:
    replies: list[Reply] = [call("rec__query", "find", sql=_instruction_sql("match")[0])]
    for ref, kind, amount_a, amount_b, why in differences:
        values: dict[str, Any] = {"ref": ref, "kind": kind, "explanation": why}
        if amount_a is not None:
            values["amount_a"] = amount_a
        if amount_b is not None:
            values["amount_b"] = amount_b
        replies.append(call("rec__differences__add", f"diff-{ref}", **values))
    return [*replies, say(f"Recorded {len(differences)} differences.")]


def _pod(world: Callable[..., World], model: FakeModel) -> World:
    w, _ = workdir_pod(world, model)
    w.docket("pod", "update", str(RECIPE), "--pod", w.pod)
    return w


def _drain(w: World) -> None:
    w.docket("run", "--pod", w.pod, "--timeout", "60", check=False)


def _routes(w: World, task_id: str) -> list[tuple[str, str, str]]:
    return [
        row
        for row in oracles.trace_skeleton(w, w.pod, task_id)
        if row[0] in ("hop_started", "command_step", "route_taken")
    ]


def test_a_difference_the_step_left_out_goes_back_once_naming_the_key_and_then_fails(
    world: Callable[..., World], fake_model: Callable[..., FakeModel]
) -> None:
    model = fake_model(
        script={
            "analyst": [*_load(), *_record(_TWO, _ONLY_A), *_record()],
        }
    )
    w = _pod(world, model)
    task_id = w.add_task(_TASK, "--pipeline", "reconcile")

    _drain(w)

    stored = w.stored_task(task_id)
    assert stored["status"] == "failed"
    assert "routing budget" in stored["reason"] and "explained" in stored["reason"]
    assert _routes(w, task_id) == [
        ("hop_started", "analyst", "load"),
        ("command_step", "loaded", "loaded"),
        ("hop_started", "analyst", "match"),
        ("command_step", "explained", "explained"),
        ("route_taken", "explained", "fail>match"),
        ("hop_started", "analyst", "match"),
        ("command_step", "explained", "explained"),
        ("route_taken", "explained", "fail>match"),
    ]
    sent_back = next(
        r for r in model.by_role("analyst") if "GATE FAILED: explained" in r.last_user_text
    )
    assert "ref=9" in sent_back.last_user_text
    assert "missing from differences" in sent_back.last_user_text
    assert "ref=2" not in sent_back.last_user_text and "ref=3" not in sent_back.last_user_text
    assert not model.by_role("writer")


def test_a_difference_the_step_invented_fails_the_check_and_cannot_be_withdrawn(
    world: Callable[..., World], fake_model: Callable[..., FakeModel]
) -> None:
    invented = ("1", "amount_differs", 1250, 1250, "the amounts look different")
    model = fake_model(
        script={
            "analyst": [*_load(), *_record(_TWO, _ONLY_A, _ONLY_B, invented), *_record()],
        }
    )
    w = _pod(world, model)
    task_id = w.add_task(_TASK, "--pipeline", "reconcile")

    _drain(w)

    assert w.stored_task(task_id)["status"] == "failed"
    sent_back = next(
        r for r in model.by_role("analyst") if "GATE FAILED: explained" in r.last_user_text
    )
    assert "ref=1" in sent_back.last_user_text
    assert "not a difference the query finds" in sent_back.last_user_text
    assert not model.by_role("writer")
    rows = w.docket("pod", "records", "differences", "--pod", w.pod, "--json").json()
    assert isinstance(rows, dict)
    assert sorted(r["ref"] for r in rows["rows"]) == ["1", "2", "3", "9"]


def test_every_difference_present_and_explained_reaches_the_report_and_the_task_is_done(
    world: Callable[..., World], fake_model: Callable[..., FakeModel]
) -> None:
    export_sql, totals_sql = _instruction_sql("report")
    model = fake_model(
        script={
            "analyst": [*_load(), *_record(_TWO, _ONLY_A, _ONLY_B)],
            "writer": [
                call("rec__export", "w1", sql=export_sql, path="differences.md", format="md"),
                call("rec__export", "w2", sql=totals_sql, path="report.md", format="md"),
                say("differences.md and report.md are written."),
            ],
        }
    )
    w, work_dir = workdir_pod(world, model)
    w.docket("pod", "update", str(RECIPE), "--pod", w.pod)
    task_id = w.add_task(_TASK, "--pipeline", "reconcile")

    _drain(w)

    assert w.stored_task(task_id)["status"] == "done", w.stored_task(task_id)
    analyst = model.by_role("analyst")
    found = next(r.tool_result("find") for r in analyst if r.tool_result("find"))
    for ref in ("only_a", "only_b", "amount_differs"):
        assert ref in (found or ""), found
    assert "12.50" not in (found or "") and '"1"' not in (found or "")
    hop = next(h for h in w.stored_task(task_id)["hops"] if h.get("stepId") == "explained")
    assert hop["ok"] is True and hop["member"] == "" and not hop.get("usage")
    assert len(model.by_role("writer")) == 3
    exported = (work_dir / "differences.md").read_text(encoding="utf-8")
    for _, kind, _, _, why in (_TWO, _ONLY_A, _ONLY_B):
        assert kind in exported and why in exported, exported
    report = (work_dir / "report.md").read_text(encoding="utf-8")
    assert "2649" in report and "2476" in report and "173" in report, report
    oracles.assert_log_verifies(w)
