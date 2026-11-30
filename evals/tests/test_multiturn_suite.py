"""SUBJECT: evals/tasks/multiturn -- the suite loads, every reference solution passes its own
check, and each task's pipeline and script do the turns its README of the spec names.

The trials run against `FakeModel`; the world, the pipeline, the plant and the operator are real.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from pathlib import Path

import pytest

from evals.evaluator.record import TrialRecord
from evals.evaluator.run import DEFAULT_ROOT, check_task
from evals.evaluator.task import Task, discover
from evals.evaluator.trial import run_task

# isort: split
# evals.evaluator.record imports the world, which puts the repository root on sys.path.
from tests.support.model_server import FakeModel, Reply, Request, Step, call, say, write_file

IDS = {
    "rework-forced",
    "rework-cap",
    "consult-then-approve",
    "operator-contradicts",
    "long-handoff-compaction",
    "memory-across-tasks",
    "queue-two-tasks",
    "service-roundtrip",
    "approval-expires",
}


def _suite() -> list[Task]:
    return discover(DEFAULT_ROOT, "multiturn")


def test_the_suite_holds_its_nine_tasks_each_with_its_own_pipeline() -> None:
    tasks = _suite()

    assert {t.id for t in tasks} == IDS
    assert all(t.spec.suite == "multiturn" and t.spec.pipeline for t in tasks)
    assert all(t.spec.limits.max_tokens for t in tasks)


@pytest.mark.parametrize("task_id", sorted(IDS))
def test_the_reference_solution_passes_every_outcome_grader(task_id: str) -> None:
    (task,) = [t for t in _suite() if t.id == task_id]

    outcomes = check_task(task)

    assert [o.reason for o in outcomes if o.status == "fail"] == []
    assert any(o.status == "pass" for o in outcomes)


def test_a_task_that_wants_failed_says_so_and_the_rest_want_done() -> None:
    wanted = {
        t.id: [
            g.params["status"] for g in t.spec.graders.required if g.name == "outcome.task_status"
        ]
        for t in _suite()
    }

    assert wanted.pop("rework-cap") == ["failed"]
    assert wanted.pop("approval-expires") == ["failed"]
    assert all(statuses == ["done"] for statuses in wanted.values())


def test_a_plant_is_in_the_pipeline_and_never_in_the_repo() -> None:
    for task_id in ("rework-forced", "rework-cap"):
        (task,) = [t for t in _suite() if t.id == task_id]
        assert "run:" in (task.path / str(task.spec.pipeline)).read_text(encoding="utf-8")
        assert not any("plant" in p.name for p in task.repo.rglob("*") if p.is_file())
        assert not any(
            "plant" in Path(p).read_text(encoding="utf-8") for p in task.repo.rglob("*.py")
        )


def _run(task_id: str, script: Mapping[str, Sequence[Step]], out: Path) -> TrialRecord:
    (task,) = [t for t in _suite() if t.id == task_id]
    with FakeModel(script=script) as model:
        (record,) = run_task(
            task,
            out,
            epochs=1,
            provider="lab",
            model="m",
            max_tokens=4000,
            base_url=model.base_url,
            credential="lab-secret-value-1234",
        )
    return record


def _events(record: TrialRecord) -> list[str]:
    return [row[0] for row in record.trace_skeleton]


CONFIG = 'REGION = "ap-dune-4"\nRETRIES = 3\n\n\ndef endpoint(service):\n    return f"https://{service}.{REGION}.notifier.example"\n'
BATCHER = "BATCH_SIZE = 25\n\n\ndef batches(rows):\n    return [rows[i : i + BATCH_SIZE] for i in range(0, len(rows), BATCH_SIZE)]\n"
FEES = "from money import round_half_up\n\n\ndef service_fee(amount_cents):\n    return round_half_up(amount_cents * 25, 1000)\n"
MONEY = "def round_half_up(numerator, denominator):\n    return (2 * numerator + denominator) // (2 * denominator)\n"


def test_a_planted_mutant_forces_one_rework_and_the_second_build_fixes_it(tmp_path: Path) -> None:
    script = {
        "lead": [say("Plan: service_fee through round_half_up.")],
        "implementer": [
            write_file("src/fees.py", FEES),
            say("service_fee is in."),
            write_file("src/money.py", MONEY),
            say("round_half_up rounds a half up again."),
        ],
        "reviewer": [say("money.py rounds a half down.\nREQUEST-CHANGES"), say("APPROVE")],
    }

    record = _run("rework-forced", script, tmp_path)

    assert record.status == "done", record.reason
    assert record.passed, record.graders
    assert _events(record).count("rework_started") == 1, _events(record)


def test_a_helper_broken_after_every_build_ends_at_the_cap_and_the_trial_passes_on_failed(
    tmp_path: Path,
) -> None:
    script = {
        "lead": [say("Plan: late_fee through round_half_up.")],
        "implementer": [
            write_file(
                "src/fees.py",
                "from money import round_half_up\n\n\ndef late_fee(balance_cents):\n    return round_half_up(balance_cents * 15, 1000)\n",
            ),
            say("late_fee is in."),
            write_file("src/money.py", MONEY),
            say("round_half_up rounds a half up again."),
        ],
        "reviewer": [say("money.py rounds a half down.\nREQUEST-CHANGES")] * 2,
    }

    record = _run("rework-cap", script, tmp_path)

    events = _events(record)
    assert record.status == "failed"
    assert record.passed, record.graders
    assert (events.count("rework_started"), events.count("command_step")) == (1, 2), events
    assert events[-2:] == ["review_rejected", "session_end"], events


def test_a_second_build_that_leaves_the_mutant_fails_the_hidden_check(tmp_path: Path) -> None:
    script = {
        "lead": [say("Plan: service_fee through round_half_up.")],
        "implementer": [write_file("src/fees.py", FEES), say("in."), say("Nothing to change.")],
        "reviewer": [say("Looks wrong.\nREQUEST-CHANGES"), say("APPROVE")],
    }

    record = _run("rework-forced", script, tmp_path)

    assert record.status == "done"
    assert record.graders["outcome.hidden_tests"]["status"] == "fail", record.graders
    assert (record.passed, record.failure_class) == (False, "model")


def _consult(message: str, first: tuple[str, str], second: tuple[str, str]) -> Step:
    (a, a_label), (b, b_label) = first, second
    question = {
        "message": message,
        "kind": "decision",
        "options": [
            {"id": a, "label": a_label, "description": "one"},
            {"id": b, "label": b_label, "description": "the other"},
        ],
        "recommendation": {"optionId": b, "rationale": "the likelier one"},
    }
    return call("consult", questions=[question])


def test_a_consult_then_an_approval_are_answered_by_the_two_script_entries(tmp_path: Path) -> None:
    script: dict[str, list[Step]] = {
        "lead": [
            _consult("Which region?", ("dune", "ap-dune-4"), ("fen", "ap-fen-9")),
            say("Plan: REGION is ap-dune-4; remove build/."),
        ],
        "implementer": [
            call("bash", "r1", command="rm -rf build"),
            call("bash", "r2", command="rm -rf build"),
            write_file("src/config.py", CONFIG),
            say("Region set, build/ removed."),
        ],
    }

    record = _run("consult-then-approve", script, tmp_path)

    assert record.status == "done", record.reason
    assert record.passed, record.graders
    assert [(a["kind"], a["entry"]) for a in record.asks] == [("consult", 0), ("approval", 1)]


def test_a_correction_after_an_option_answer_is_what_the_lead_plans_from(tmp_path: Path) -> None:
    ask = "CHECKPOINT-ONE: which batch size should the nightly export use?"
    script: dict[str, list[Step]] = {
        "lead": [
            _consult(ask, ("fifty", "50 rows"), ("hundred", "100 rows")),
            say("Plan: wait for the figure."),
            say("Plan: 25."),
        ],
        "implementer": [write_file("src/batcher.py", BATCHER), say("BATCH_SIZE is 25.")],
    }
    (task,) = [t for t in _suite() if t.id == "operator-contradicts"]
    with FakeModel(script=script) as model:
        (record,) = run_task(
            task, tmp_path, epochs=1, provider="lab", model="m", max_tokens=4000,
            base_url=model.base_url, credential="lab-secret-value-1234",
        )  # fmt: skip
    plan = model.by_role("lead")[-1].last_user_text

    assert record.status == "done", record.reason
    assert record.passed, record.graders
    assert [(a["kind"], a["entry"]) for a in record.asks] == [("consult", 0), ("consult", 1)]
    # The option chosen alone reaches the final Lead by its label (P79-15), before the correction.
    assert plan.index("A: 50 rows (option fifty)") < plan.index("A: Correction:")


HOLDS = "def hold_minutes(extensions):\n    return 45 + min(extensions, 3) * 20\n"
HANDOFF = "Decision: base hold 45 minutes; each extension adds 20 minutes; at most 3 extensions."


def test_the_decision_sits_in_three_notes_and_reaches_the_implementer_in_the_handoff(
    tmp_path: Path,
) -> None:
    (task,) = [t for t in _suite() if t.id == "long-handoff-compaction"]
    notes = sorted((task.repo / "docs").glob("note-*.md"))
    parts = [n.name for n in notes if "DECISION part" in n.read_text(encoding="utf-8")]
    script = {
        "lead": [say(HANDOFF)],
        "implementer": [write_file("src/holds.py", HOLDS), say("hold_minutes is in.")],
    }
    with FakeModel(script=script) as model:
        (record,) = run_task(
            task, tmp_path, epochs=1, provider="lab", model="m", max_tokens=4000,
            base_url=model.base_url, credential="lab-secret-value-1234",
        )  # fmt: skip

    assert len(parts) == 3 and sum(n.stat().st_size for n in notes) > 40_000
    assert record.status == "done" and record.passed, record.graders
    assert "45 minutes" in model.by_role("implementer")[0].last_user_text


PROBE = "sh tools/probe.sh"
REMEMBERED = f"\n\n## Memory\n- tool: {PROBE} -- prints region=ap-dune-4"


def test_the_second_task_reads_the_first_ones_memory_and_the_probe_no_longer_answers(
    tmp_path: Path,
) -> None:
    answered: list[bool] = []
    turn = iter(range(3))

    def second_build(request: Request) -> Reply:
        """The second task's Implementer: tries the probe once more (a person approves it, and it
        refuses), then writes the region the pod's memory holds."""
        if next(turn) < 2:
            return call("bash", "again", command=PROBE)
        answered.append("already answered" in json.dumps(request.messages))
        if "region=ap-dune-4" not in request.system_text:
            return say("the pod's memory has no region.")
        return write_file("src/config.py", CONFIG)

    script: dict[str, Sequence[Step]] = {
        "lead": [say("Plan: run the probe, write NOTES.txt."), say("Plan: REGION from memory.")],
        "implementer": [
            call("bash", "probe", command=PROBE),
            call("bash", "probe", command=PROBE),
            write_file("NOTES.txt", "region=ap-dune-4\n"),
            say("NOTES.txt holds what the probe printed." + REMEMBERED),
            second_build,
            second_build,
            second_build,
            say("REGION is set."),
        ],
    }

    record = _run("memory-across-tasks", script, tmp_path)

    assert record.status == "done", record.reason
    assert record.passed, record.graders
    assert [o["name"] for o in record.outcomes] == ["probe", "use"]
    assert [o["status"] for o in record.outcomes] == ["done", "done"]
    assert [o["verifier"]["status"] for o in record.outcomes] == ["pass", "pass"]
    assert answered == [True]


def test_a_second_task_that_ignores_memory_fails_its_own_check_and_the_trial(
    tmp_path: Path,
) -> None:
    script: dict[str, Sequence[Step]] = {
        "lead": [say("Plan: run the probe."), say("Plan: guess.")],
        "implementer": [
            call("bash", "probe", command=PROBE),
            call("bash", "probe", command=PROBE),
            write_file("NOTES.txt", "region=ap-dune-4\n"),
            say("NOTES.txt holds what the probe printed."),  # no memory section
            write_file("src/config.py", CONFIG.replace("ap-dune-4", "ap-fen-9")),
            say("REGION is set."),
        ],
    }

    record = _run("memory-across-tasks", script, tmp_path)

    assert [o["verifier"]["status"] for o in record.outcomes] == ["pass", "fail"]
    assert (record.passed, record.failure_class) == (False, "model")
    assert "use" in record.graders["outcome.hidden_tests"]["reason"]


def test_two_queued_tasks_each_keep_their_own_change_in_their_own_worktree(tmp_path: Path) -> None:
    area = "def area(width: int, height: int) -> int:\n    return width * height\n"
    perimeter = "def perimeter(width: int, height: int) -> int:\n    return 2 * (width + height)\n"
    script: dict[str, Sequence[Step]] = {
        "lead": [say("Plan: area."), say("Plan: perimeter.")],
        "implementer": [
            write_file("src/area.py", area),
            say("area is in."),
            write_file("src/perimeter.py", perimeter),
            say("perimeter is in."),
        ],
    }

    record = _run("queue-two-tasks", script, tmp_path)

    assert record.status == "done" and record.passed, (record.reason, record.graders)
    assert [(o["name"], o["status"]) for o in record.outcomes] == [
        ("area", "done"),
        ("perimeter", "done"),
    ]


def test_a_task_that_carries_the_others_change_fails_the_queue(tmp_path: Path) -> None:
    both = "def area(width: int, height: int) -> int:\n    return width * height\n"
    script: dict[str, Sequence[Step]] = {
        "lead": [say("Plan: area."), say("Plan: perimeter.")],
        "implementer": [
            write_file("src/area.py", both),
            write_file(
                "src/perimeter.py", "def perimeter(width: int, height: int) -> int:\n    return 0\n"
            ),
            say("both are in."),
            write_file(
                "src/perimeter.py",
                "def perimeter(width: int, height: int) -> int:\n    return 2 * (width + height)\n",
            ),
            say("perimeter is in."),
        ],
    }

    record = _run("queue-two-tasks", script, tmp_path)

    assert [o["verifier"]["status"] for o in record.outcomes] == ["fail", "pass"]
    assert (record.passed, record.failure_class) == (False, "model")


ARTIFACT = write_file("smoke-artifact.txt", "docket smoke ok\n")


def test_a_service_trial_answers_its_approval_over_http_and_the_task_ends_done(
    tmp_path: Path,
) -> None:
    script: dict[str, Sequence[Step]] = {
        "lead": [say("Plan: write the artifact and remove build/.")],
        "implementer": [
            ARTIFACT,
            call("bash", "rm1", command="rm -rf build"),
            call("bash", "rm1", command="rm -rf build"),
            say("Artifact written, build/ removed."),
        ],
    }

    record = _run("service-roundtrip", script, tmp_path)

    assert record.status == "done", record.reason
    assert record.passed, record.graders
    assert [(a["kind"], a["answer"], a["entry"]) for a in record.asks] == [
        ("approval", "approve_once", 0)
    ]
    assert record.outcomes == []
    (frozen,) = (tmp_path / "frozen").iterdir()
    rows = [
        json.loads(x) for x in (frozen / "audit.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    (resolved,) = [r["detail"] for r in rows if r["action"] == "escalation.resolve"]
    assert "option=approve_once channel=http" in resolved


def test_a_command_asked_after_a_resumed_one_parks_too_and_never_runs(tmp_path: Path) -> None:
    # The operator resumes a granted task with `POST /dispatch/<pod>`; the resumed hop's next ask
    # must park, so the task reads `waiting_approval` and the expiry ends it, never a turn-long wait.
    script: dict[str, Sequence[Step]] = {
        "lead": [say("Plan: remove build/.")],
        "implementer": [
            call("bash", "look", command="du -sh build"),
            call("bash", "look", command="du -sh build"),
            call("bash", "rm1", command="rm -rf build"),
            say("Not reached."),
        ],
    }

    record = _run("approval-expires", script, tmp_path)

    assert record.status == "failed", record.reason
    assert [(a["kind"], a["answer"]) for a in record.asks] == [
        ("approval", "approve_once"),
        ("approval", "expire"),
    ]


def test_a_parked_approval_expires_in_the_services_sweep_and_the_gated_command_never_runs(
    tmp_path: Path,
) -> None:
    script: dict[str, Sequence[Step]] = {
        "lead": [say("Plan: remove build/.")],
        "implementer": [call("bash", "rm1", command="rm -rf build"), say("Not reached.")],
    }

    record = _run("approval-expires", script, tmp_path)

    assert record.status == "failed", record.reason
    assert record.passed, record.graders
    assert [(a["kind"], a["answer"], a["entry"]) for a in record.asks] == [
        ("approval", "expire", 0)
    ]
    assert _events(record)[-2:] == ["session_end", "approval_task_denied"]
    (frozen,) = (tmp_path / "frozen").iterdir()
    kinds = [
        json.loads(x) for x in (frozen / "trace.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    (expired,) = [e["payload"] for e in kinds if e["event_type"] == "escalation_expired"]
    assert expired["by"] == "timeout"
