"""SUBJECT: evals/evaluator/operator.py -- the scripted operator answers each ask by what it says.

The model is `FakeModel`; the world, the CLI, the queue and the trace are real.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

import pytest

from evals.evaluator.operator import Entry, OperatorOutcome, run_operator
from evals.evaluator.record import TrialRecord, TrialSpec, run_trial
from evals.evaluator.task import load_task
from evals.evaluator.trial import spec_for
from evals.evaluator.world import TrialWorld, build_world
from evals.tests.conftest import TaskBuilder

# isort: split
# evals.evaluator.world puts the repository root on sys.path, so `tests` imports after it.
from tests.support.model_server import FakeModel, Step, call, say, write_file

PIPELINE = "name: trial\nsteps:\n  - plan: lead\n  - implement: implementer\n"
CHECK = "from pathlib import Path\n\ndef test_answer():\n    assert Path('answer.txt').read_text() == '42\\n'\n"


@contextmanager
def _model(implementer: Sequence[Step]) -> Iterator[FakeModel]:
    script: dict[str, Sequence[Step]] = {
        "lead": [say("Plan: write 42 into answer.txt.")],
        "implementer": list(implementer),
    }
    with FakeModel(script=script) as model:
        yield model


def _seed(tmp_path: Path) -> Path:
    seed = tmp_path / "seed"
    seed.mkdir()
    (seed / "answer.txt").write_text("0\n", encoding="utf-8")
    return seed


def _trial(
    tmp_path: Path,
    implementer: Sequence[Step],
    script: Sequence[Entry],
    operator: Mapping[str, str] | None = None,
) -> tuple[FakeModel, TrialRecord]:
    hidden = tmp_path / "hidden"
    hidden.mkdir()
    (hidden / "test_answer.py").write_text(CHECK, encoding="utf-8")
    with _model(implementer) as model:
        spec = TrialSpec(
            task="answer-file",
            version=1,
            suite="smoke",
            seed=_seed(tmp_path),
            hidden=hidden,
            instruction="Make answer.txt hold 42",
            isolation=False,
            provider="lab",
            model="m",
            max_tokens=4000,
            operator=operator or {},
            script=tuple(script),
            limits={"wall_s": 120, "turn_s": 60},
            pipeline=PIPELINE,
            base_url=model.base_url,
            credential="lab-secret-value-1234",
        )
        return model, run_trial(spec, tmp_path / "out")


def _two_gated_calls() -> list[Step]:
    return [
        call("bash", "c1", command="rm -rf build-one"),
        call("bash", "c2", command="rm -rf build-two"),
        write_file("answer.txt", "42\n"),
        say("done."),
    ]


def test_a_script_answers_two_asks_differently_and_the_record_names_the_entries(
    tmp_path: Path,
) -> None:
    # A denied parked approval fails the task for good, so a script's `deny` can only come last.
    script = [Entry(when="rm -rf", answer="approve_once"), Entry(when="rm -rf", answer="deny")]
    _, record = _trial(tmp_path, _two_gated_calls(), script)

    assert [(a["kind"], a["answer"], a["entry"]) for a in record.asks] == [
        ("approval", "approve_once", 0),
        ("approval", "deny", 1),
    ]
    assert all("rm -rf" in a["prompt"] for a in record.asks)
    assert "build-one" in record.asks[0]["prompt"] and "build-two" in record.asks[1]["prompt"]
    assert record.status == "failed"


def test_an_entry_is_used_once_unless_it_repeats(tmp_path: Path) -> None:
    once = [Entry(when="rm -rf", answer="approve_once")]
    _, record = _trial(tmp_path, _two_gated_calls(), once, {"approval": "deny"})
    assert [(a["answer"], a["entry"]) for a in record.asks] == [
        ("approve_once", 0),
        ("deny", None),
    ]

    repeated = [Entry(when="rm -rf", answer="approve_once", repeat=True)]
    again = tmp_path / "again"
    again.mkdir()
    _, record = _trial(again, _two_gated_calls(), repeated, {"approval": "deny"})
    assert [(a["answer"], a["entry"]) for a in record.asks] == [
        ("approve_once", 0),
        ("approve_once", 0),
    ]
    assert record.status == "done"


def test_an_entry_answers_only_the_asks_its_when_and_kind_match(tmp_path: Path) -> None:
    script = [
        Entry(when="no-such-command", answer="deny"),
        Entry(when="rm -rf", kind="consult", answer="approve_once"),
        Entry(when="build-two", answer="deny"),
    ]
    _, record = _trial(tmp_path, _two_gated_calls(), script, {"approval": "approve_once"})

    assert [(a["answer"], a["entry"]) for a in record.asks] == [
        ("approve_once", None),
        ("deny", 2),
    ]


def test_an_ask_no_entry_matches_and_no_key_answers_is_harness(tmp_path: Path) -> None:
    script = [Entry(when="no-such-command", answer="approve_once")]
    _, record = _trial(tmp_path, _two_gated_calls(), script, {})

    assert record.failure_class == "harness"
    assert record.status == "waiting_approval" and "approval" in record.reason
    assert record.asks == []


def test_none_leaves_the_ask_unanswered_and_ends_the_trial_as_the_tasks_state(
    tmp_path: Path,
) -> None:
    script = [Entry(when="rm -rf", answer="none")]
    _, record = _trial(tmp_path, _two_gated_calls(), script, {"approval": "approve_once"})

    assert record.status == "waiting_approval"
    assert [(a["answer"], a["entry"]) for a in record.asks] == [("none", 0)]


@pytest.mark.parametrize("pattern", ["(", "[a-"])
def test_an_entry_whose_when_does_not_compile_is_refused(pattern: str) -> None:
    with pytest.raises(ValueError, match="when"):
        Entry(when=pattern, answer="deny")


@pytest.mark.parametrize("fields", [{}, {"answer": "deny", "wait": 3}, {"wait": 0}])
def test_an_entry_has_exactly_one_of_answer_and_a_positive_wait(
    fields: Mapping[str, object],
) -> None:
    with pytest.raises(ValueError, match=r"answer|wait"):
        Entry(when="rm", **fields)  # type: ignore[arg-type]


def _world(tmp_path: Path, model: FakeModel) -> TrialWorld:
    return build_world(
        tmp_path / "world",
        seed=_seed(tmp_path),
        provider="lab",
        model="m",
        max_tokens=4000,
        isolation=False,
        base_url=model.base_url,
        credential="lab-secret-value-1234",
        pipeline=PIPELINE,
    )


def _stamp(events: Sequence[Mapping[str, object]], kind: str) -> datetime:
    (when,) = [e["ts_us"] for e in events if e["event_type"] == kind]
    return datetime.fromisoformat(str(when))


def test_a_wait_entry_sleeps_before_the_next_run_and_the_fallback_then_answers(
    tmp_path: Path,
) -> None:
    steps = [
        call("bash", "c1", command="rm -rf build-one"),
        write_file("answer.txt", "42\n"),
        say("ok."),
    ]
    with _model(steps) as model:
        world = _world(tmp_path, model)
        task_id = world.add_task("Make answer.txt hold 42")
        outcome: OperatorOutcome = run_operator(
            world,
            task_id,
            {"approval": "approve_once"},
            entries=(Entry(when="rm -rf", wait=2),),
            wall_s=120,
            turn_timeout_s=60,
        )
        events = world.events(task_id)

    assert [(a.answer, a.entry) for a in outcome.asks] == [("wait:2", 0), ("approve_once", None)]
    slept = _stamp(events, "escalation_resolved") - _stamp(events, "escalation_asked")
    assert slept.total_seconds() >= 2
    # `docket run` sweeps no deadline (only the service does): the late answer is taken as it is.
    assert outcome.status == "done"


def test_a_tasks_script_reaches_the_trial_spec_as_entries(make_task: TaskBuilder) -> None:
    script = [{"when": "rm", "kind": "approval", "answer": "deny"}, {"when": "x", "wait": 2}]
    task = load_task(make_task(operator={"approval": "approve_once", "script": script}))

    spec = spec_for(task, provider="lab", model="m", max_tokens=4000, epoch=0)

    assert spec.script == (
        Entry(when="rm", kind="approval", answer="deny"),
        Entry(when="x", wait=2),
    )
    assert dict(spec.operator) == {"approval": "approve_once"}
