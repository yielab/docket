"""SUBJECT: evals/evaluator/nightly.py -- the per-task alarm against a base, and the `run` and
`nightly` commands: synthetic `trials.jsonl` lines for the alarm, `FakeModel` for the commands."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from evals.evaluator.nightly import alarms, generation_rate, unpaired, void_line
from evals.evaluator.rates import call_rates
from evals.evaluator.run import app
from evals.tests.conftest import CHECKED_POD, FIXED, TaskBuilder
from evals.tests.lines import trial

# isort: split
# evals.evaluator.trial imports the world, which puts the repository root on sys.path.
from tests.support.model_server import FakeModel, Step, say, write_file

runner = CliRunner()


def epochs(task: str, passes: int, total: int = 3) -> list[dict[str, Any]]:
    return [trial(task, i < passes, "model", epoch=i) for i in range(total)]


def tasks(passes: dict[str, int]) -> list[dict[str, Any]]:
    return [line for task, count in passes.items() for line in epochs(task, count)]


def write_run(directory: Path, lines: list[dict[str, Any]]) -> Path:
    directory.mkdir(parents=True)
    text = "".join(json.dumps(line) + "\n" for line in lines)
    (directory / "trials.jsonl").write_text(text, encoding="utf-8")
    return directory


def test_a_task_that_was_three_of_three_and_is_now_one_of_three_alarms() -> None:
    base = tasks({"a@1": 3, "b@1": 3})
    head = tasks({"a@1": 1, "b@1": 3})

    (alarm,) = alarms(head, base)

    assert alarm.task == "a@1"
    assert (alarm.base_passes, alarm.base_n, alarm.head_passes, alarm.head_n) == (3, 3, 1, 3)
    assert "a@1" in str(alarm) and "3/3" in str(alarm) and "1/3" in str(alarm)


def test_two_of_three_does_not_alarm_nor_does_a_base_that_was_not_perfect() -> None:
    assert alarms(tasks({"a@1": 2}), tasks({"a@1": 3})) == []
    assert alarms(tasks({"a@1": 0}), tasks({"a@1": 2})) == []


def test_infra_and_harness_failures_are_excluded_before_counting() -> None:
    head = [trial("a@1", True), trial("a@1", False, "infra"), trial("a@1", False, "harness")]
    assert alarms(head, tasks({"a@1": 3})) == []
    model = [
        trial("a@1", False, "infra"),
        trial("a@1", False, "model"),
        trial("a@1", False, "model"),
    ]
    assert [a.task for a in alarms(model, tasks({"a@1": 3}))] == ["a@1"]
    base = [*epochs("a@1", 2), trial("a@1", False, "infra", epoch=2)]
    assert alarms(tasks({"a@1": 0}), base) == [], "an infra trial must not make a perfect base"


def test_a_task_new_or_changed_in_version_is_listed_never_alarmed() -> None:
    base = tasks({"a@1": 3, "gone@1": 3})
    head = tasks({"a@2": 0, "new@1": 0})

    assert alarms(head, base) == []
    notes = unpaired(head, base)
    assert any("a: version 1 -> 2" in n for n in notes)
    assert any("new@1" in n and "not in the base" in n for n in notes)


def test_a_task_with_no_counted_trial_is_listed_as_unscored() -> None:
    head = [trial("a@1", False, "infra", epoch=i) for i in range(3)]
    assert any("a@1" in n and "no counted" in n for n in unpaired(head, tasks({"a@1": 3})))


def _tree(make_task: TaskBuilder) -> Path:
    return make_task().parent.parent


def _lazy_script() -> dict[str, list[Step]]:
    return {
        "lead": [say("Plan: leave it.")],
        "implementer": [say("done")],
        "reviewer": [say("APPROVE")],
    }


def test_nightly_exits_one_and_names_the_task_that_regressed(
    make_task: TaskBuilder, tmp_path: Path
) -> None:
    root = _tree(make_task)
    base = write_run(tmp_path / "base", tasks({"fix-add@1": 3}))
    out = tmp_path / "out"
    with FakeModel(script=_lazy_script(), repeat_last=True) as model:
        done = runner.invoke(
            app,
            [
                "nightly",
                "--root",
                str(root),
                "--base",
                str(base),
                "--out",
                str(out),
                "--base-url",
                model.base_url,
                "--epochs",
                "2",
            ],
        )

    assert done.exit_code == 1, done.output
    assert "ALARM fix-add@1" in done.output
    lines = (out / "trials.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2 and not json.loads(lines[0])["passed"]


def test_nightly_with_no_base_reports_and_exits_zero(
    make_task: TaskBuilder, tmp_path: Path
) -> None:
    root = _tree(make_task)
    with FakeModel(script=_lazy_script(), repeat_last=True) as model:
        done = runner.invoke(
            app,
            [
                "nightly",
                "--root",
                str(root),
                "--out",
                str(tmp_path / "out"),
                "--base-url",
                model.base_url,
                "--epochs",
                "1",
            ],
        )

    assert done.exit_code == 0, done.output
    assert "no base" in done.output and "ALARM" not in done.output


def test_nightly_with_a_base_that_cannot_be_found_fails_before_running(tmp_path: Path) -> None:
    out = tmp_path / "o"
    done = runner.invoke(app, ["nightly", "--base", str(tmp_path / "nope"), "--out", str(out)])

    assert done.exit_code == 1 and done.output.startswith("FAIL")
    assert not out.exists()


def test_nightly_with_no_regression_tasks_says_so_and_exits_zero(tmp_path: Path) -> None:
    (tmp_path / "tasks" / "regression").mkdir(parents=True)
    done = runner.invoke(
        app, ["nightly", "--root", str(tmp_path / "tasks"), "--out", str(tmp_path / "o")]
    )

    assert done.exit_code == 0 and "no tasks" in done.output


def test_run_writes_the_trials_and_a_summary_with_the_verdict_line_first(
    make_task: TaskBuilder, tmp_path: Path
) -> None:
    root = _tree(make_task)
    script = {
        "lead": [say("Plan: fix add().")],
        "implementer": [write_file("calc.py", FIXED), say("add() adds.")],
        "reviewer": [say("APPROVE")],
    }
    out = tmp_path / "out"
    with FakeModel(script=script) as model:
        done = runner.invoke(
            app,
            [
                "run",
                "regression",
                "--root",
                str(root),
                "--provider",
                "lab",
                "--model",
                "m",
                "--epochs",
                "1",
                "--out",
                str(out),
                "--base-url",
                model.base_url,
            ],
        )

    assert done.exit_code == 0, done.output
    (line,) = (out / "trials.jsonl").read_text(encoding="utf-8").splitlines()
    assert json.loads(line)["task"] == "fix-add@1"
    first = (out / "summary.md").read_text(encoding="utf-8").splitlines()[0]
    assert first.startswith("regression | lab/m | 1 tasks x 1 epochs")
    assert done.output.splitlines()[0] == first
    assert json.loads((out / "summary.json").read_text(encoding="utf-8"))["trials"] == 1


def test_run_refuses_a_remote_key_variable_that_is_not_set(
    make_task: TaskBuilder, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = _tree(make_task)
    out = tmp_path / "o"
    monkeypatch.delenv("EVAL_TEST_KEY", raising=False)

    done = runner.invoke(
        app,
        [
            "run",
            "regression",
            "--root",
            str(root),
            "--provider",
            "p",
            "--model",
            "m",
            "--credential-env",
            "EVAL_TEST_KEY",
            "--out",
            str(out),
        ],
    )

    assert done.exit_code == 1 and "EVAL_TEST_KEY" in done.output
    assert not out.exists()


TODAYS_RECORD_KEYS = {
    "task", "suite", "model", "docket_commit", "epoch", "prompt_hashes", "graders",
    "failure_class", "tokens", "wall_s", "asks", "denials", "trace_skeleton",
    "transcript_path", "verifier", "status", "reason", "passed", "schema",
    "sampling", "rate", "load",
}  # fmt: skip

DONE = {"required": ["outcome.hidden_tests", {"outcome.task_status": {"status": "done"}}]}


def _run_variant(
    root: Path, out: Path, base_url: str, *flags: str
) -> tuple[Any, list[dict[str, Any]]]:
    done = runner.invoke(
        app,
        [
            *("run", "regression", "--root", str(root), "--provider", "lab", "--model", "m"),
            *("--epochs", "1", "--out", str(out), "--base-url", base_url, *flags),
        ],
    )
    found = out / "trials.jsonl"
    lines = found.read_text(encoding="utf-8").splitlines() if found.is_file() else []
    return done, [json.loads(line) for line in lines]


def _gate(record: dict[str, Any]) -> list[str]:
    """What the Implementer's verify gate recorded, in order."""
    return [step[2] for step in record["trace_skeleton"] if step[0] == "verification"]


def _fixing_script() -> dict[str, list[Step]]:
    return {
        "lead": [say("Plan: fix add().")],
        "implementer": [write_file("calc.py", FIXED), say("add() adds.")],
        "reviewer": [say("APPROVE")],
    }


def test_a_suite_under_solo_gate_runs_one_hop_per_task_and_the_record_names_it(
    make_task: TaskBuilder, tmp_path: Path
) -> None:
    root = _tree(lambda: make_task(graders=DONE, pod=CHECKED_POD))
    with FakeModel(script=_fixing_script()) as model:
        done, (record,) = _run_variant(
            root, tmp_path / "out", model.base_url, "--variant", "solo-gate"
        )

    assert done.exit_code == 0, done.output
    assert record["variant"] == "solo-gate" and "reviewer_model" not in record
    assert record["passed"] is True and record["status"] == "done"
    hops = [step for step in record["trace_skeleton"] if step[0] == "hop_started"]
    assert [step[1] for step in hops] == ["implementer"]
    assert _gate(record) == ["passed"]
    assert model.by_role("lead") == [] and model.by_role("reviewer") == []


@pytest.mark.parametrize(
    ("variant", "hops"), [("solo-gate", ["implementer"]), ("team", ["lead", "implementer"])]
)
def test_work_the_public_check_rejects_does_not_end_done_under_either_team(
    make_task: TaskBuilder, tmp_path: Path, variant: str, hops: list[str]
) -> None:
    root = _tree(lambda: make_task(graders=DONE, pod=CHECKED_POD))
    with FakeModel(script=_lazy_script()) as model:
        done, (record,) = _run_variant(root, tmp_path / "out", model.base_url, "--variant", variant)

    assert done.exit_code == 0, done.output
    assert record["status"] == "failed" and record["passed"] is False
    assert [s[1] for s in record["trace_skeleton"] if s[0] == "hop_started"] == hops
    assert model.by_role("reviewer") == []


def test_a_suite_under_team_is_todays_record_plus_the_variant_key(
    make_task: TaskBuilder, tmp_path: Path
) -> None:
    root = _tree(lambda: make_task(graders=DONE))
    with FakeModel(script=_fixing_script()) as model:
        _, (named,) = _run_variant(root, tmp_path / "a", model.base_url, "--variant", "team")
    with FakeModel(script=_fixing_script()) as model:
        _, (bare,) = _run_variant(root, tmp_path / "b", model.base_url)

    for record in (named, bare):
        assert set(record) == TODAYS_RECORD_KEYS | {"variant"}
        assert record["variant"] == "team"
        hops = [step[1] for step in record["trace_skeleton"] if step[0] == "hop_started"]
        assert hops == ["lead", "implementer", "reviewer"]


def test_team_cross_pins_the_reviewer_to_the_named_model_and_records_it(
    make_task: TaskBuilder, tmp_path: Path
) -> None:
    root = _tree(lambda: make_task(graders=DONE))
    flags = ["--variant", "team-cross", "--reviewer-model", "second"]
    with FakeModel(script=_fixing_script(), models=("m", "second")) as model:
        done, (record,) = _run_variant(root, tmp_path / "out", model.base_url, *flags)

    assert done.exit_code == 0, done.output
    assert (record["variant"], record["reviewer_model"], record["model"]) == (
        "team-cross",
        "second",
        "lab/m",
    )
    served = {role: {r.body["model"] for r in model.by_role(role)} for role in _fixing_script()}
    assert served == {"lead": {"m"}, "implementer": {"m"}, "reviewer": {"second"}}


@pytest.mark.parametrize(
    "flags",
    [
        ["--variant", "duo"],
        ["--variant", "team-cross"],
        ["--variant", "team", "--reviewer-model", "second"],
    ],
    ids=["unknown", "cross-without-model", "model-without-cross"],
)
def test_a_variant_the_flags_do_not_make_is_refused_before_any_trial(
    make_task: TaskBuilder, tmp_path: Path, flags: list[str]
) -> None:
    root = _tree(make_task)
    done, lines = _run_variant(root, tmp_path / "out", "http://127.0.0.1:9/v1", *flags)

    assert done.exit_code == 1 and done.output.startswith("FAIL"), done.output
    assert lines == [] and not (tmp_path / "out").exists()


def test_solo_gate_refuses_the_whole_run_naming_a_task_it_cannot_express(
    make_task: TaskBuilder, tmp_path: Path
) -> None:
    root = _tree(lambda: make_task(pod=CHECKED_POD))
    judge = make_task("judge", pipeline="pipeline.yaml")
    (judge / "pipeline.yaml").write_text(
        "name: j\nsteps:\n  - review: reviewer\n    verdict: [APPROVE, REQUEST-CHANGES]\n",
        encoding="utf-8",
    )
    done, lines = _run_variant(
        root, tmp_path / "out", "http://127.0.0.1:9/v1", "--variant", "solo-gate"
    )

    assert done.exit_code == 1 and "judge" in done.output, done.output
    assert lines == [] and not (tmp_path / "out").exists()


def test_run_takes_several_selectors_and_holds_only_the_tasks_they_name(
    make_task: TaskBuilder, tmp_path: Path
) -> None:
    root = _tree(make_task)
    make_task("other")
    make_task("left-out")
    done = runner.invoke(
        app,
        [
            *("run", "fix-add", "other", "fix-add", "--root", str(root), "--provider", "lab"),
            *("--model", "m", "--base-url", "http://127.0.0.1:9/v1", "--variant", "solo-gate"),
            *("--out", str(tmp_path / "out")),
        ],
    )

    assert done.exit_code == 1, done.output
    assert done.output.count("fix-add:") == 1 and "other:" in done.output
    assert "left-out" not in done.output


def test_solo_gate_refuses_the_whole_run_when_a_task_has_no_public_check(
    make_task: TaskBuilder, tmp_path: Path
) -> None:
    root = _tree(make_task)
    done, lines = _run_variant(
        root, tmp_path / "out", "http://127.0.0.1:9/v1", "--variant", "solo-gate"
    )

    assert done.exit_code == 1 and "fix-add" in done.output, done.output
    assert "public check" in done.output
    assert lines == [] and not (tmp_path / "out").exists()


def test_nightly_refuses_a_base_of_another_variant_before_running(
    make_task: TaskBuilder, tmp_path: Path
) -> None:
    root = _tree(make_task)
    base = write_run(
        tmp_path / "base", [{**line, "variant": "solo-gate"} for line in tasks({"fix-add@1": 3})]
    )
    out = tmp_path / "out"

    done = runner.invoke(
        app,
        [
            *("nightly", "--root", str(root), "--base", str(base), "--out", str(out)),
            *("--base-url", "http://127.0.0.1:9/v1"),
        ],
    )

    assert done.exit_code == 1 and "solo-gate" in done.output and "team" in done.output
    assert not out.exists()


def _frozen_trace(run: Path, label: str, calls: list[tuple[float, int]]) -> None:
    """A frozen trace with one `request_fit` -> `llm_call` pair per (seconds, output tokens)."""
    events: list[dict[str, Any]] = []
    for seconds, tokens in calls:
        events.append({"event_type": "request_fit", "ts_us": "2026-11-29T10:00:00.000000Z"})
        stamp = f"2026-11-29T10:00:{seconds:09.6f}Z"
        payload = {"ok": True, "outputTokens": tokens}
        events.append({"event_type": "llm_call", "ts_us": stamp, "payload": payload})
    trace = run / "frozen" / label / "trace.jsonl"
    trace.parent.mkdir(parents=True, exist_ok=True)
    trace.write_text("".join(json.dumps(e) + "\n" for e in events), encoding="utf-8")


def test_the_generation_rate_is_the_median_over_answered_calls_of_more_than_fifty_tokens(
    tmp_path: Path,
) -> None:
    _frozen_trace(tmp_path, "a-v1-e0", [(10.0, 150), (10.0, 100), (1.0, 40)])
    _frozen_trace(tmp_path, "a-v1-e1", [(5.0, 100)])
    assert generation_rate(tmp_path) == pytest.approx(15.0)
    assert generation_rate(tmp_path / "missing") is None


def test_a_run_under_half_the_bases_rate_is_void_and_one_above_is_not() -> None:
    line = void_line(5.1, 16.1)
    assert line is not None and line.startswith("VOID") and "5.1" in line and "16.1" in line
    assert void_line(9.0, 16.1) is None
    assert void_line(None, 16.1) is None and void_line(5.0, None) is None


def test_a_void_nightly_raises_no_alarm_and_exits_one(
    make_task: TaskBuilder, tmp_path: Path
) -> None:
    root = _tree(make_task)
    base = write_run(tmp_path / "base", tasks({"fix-add@1": 3}))
    _frozen_trace(base, "fix-add-v1-e0", [(0.000001, 10**9)])
    out = tmp_path / "out"
    script = dict(_lazy_script())
    script["lead"] = [say("Plan: leave it. " + "word " * 100)]
    with FakeModel(script=script, repeat_last=True) as model:
        done = runner.invoke(
            app,
            [
                "nightly",
                "--root",
                str(root),
                "--base",
                str(base),
                "--out",
                str(out),
                "--base-url",
                model.base_url,
                "--epochs",
                "2",
            ],
        )

    assert done.exit_code == 1, done.output
    assert "VOID" in done.output and "ALARM" not in done.output


def _sampling_run(
    make_task: TaskBuilder, tmp_path: Path, *flags: str
) -> tuple[Any, dict[str, Any], FakeModel, str]:
    root = _tree(lambda: make_task(graders=DONE))
    out = tmp_path / "out"
    with FakeModel(script=_fixing_script()) as model:
        done, (record,) = _run_variant(root, out, model.base_url, *flags)
    first = (out / "summary.md").read_text(encoding="utf-8").splitlines()[0]
    assert done.exit_code == 0, done.output
    return done, record, model, first


def _sent(model: FakeModel) -> list[Any]:
    return [r.body.get("temperature", "absent") for r in model.requests]


def test_a_declared_temperature_reaches_every_request_and_the_record_and_the_verdict(
    make_task: TaskBuilder, tmp_path: Path
) -> None:
    _, record, model, first = _sampling_run(make_task, tmp_path, "--temperature", "0.3")

    assert record["sampling"] == {"temperature": 0.3}
    assert model.requests and set(_sent(model)) == {0.3}
    assert record["rate"] is None or record["rate"] > 0
    assert set(record["load"]) == {"start", "end"}
    assert all(isinstance(v, float) for v in record["load"].values())
    assert " | temperature 0.3 | rate " in first
    assert first.endswith(" tok/s") or first.endswith("rate n/a")


def test_a_run_against_the_local_endpoint_defaults_to_a_temperature_of_0_7(
    make_task: TaskBuilder, tmp_path: Path
) -> None:
    _, record, model, first = _sampling_run(make_task, tmp_path)

    assert record["sampling"] == {"temperature": 0.7}
    assert set(_sent(model)) == {0.7}
    assert "temperature 0.7" in first


def test_a_hosted_style_run_with_no_flag_sends_no_temperature(
    make_task: TaskBuilder, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("EVAL_TEST_KEY", "hosted-key-value-1234")
    _, record, model, first = _sampling_run(
        make_task, tmp_path, "--credential-env", "EVAL_TEST_KEY"
    )

    assert record["sampling"] == {}
    assert model.requests and set(_sent(model)) == {"absent"}
    assert "temperature unset" in first


def test_nightly_takes_a_temperature_and_defaults_to_0_7(
    make_task: TaskBuilder, tmp_path: Path
) -> None:
    root = _tree(make_task)
    sent: list[Any] = []
    for flags in ([], ["--temperature", "0.2"]):
        with FakeModel(script=_lazy_script(), repeat_last=True) as model:
            done = runner.invoke(
                app,
                [
                    *("nightly", "--root", str(root), "--base-url", model.base_url),
                    *("--epochs", "1", "--out", str(tmp_path / f"out{len(sent)}"), *flags),
                ],
            )
        assert done.exit_code == 0, done.output
        sent.append(set(_sent(model)))

    assert sent == [{0.7}, {0.2}]


def test_the_call_rates_of_a_trace_are_public_and_the_median_is_the_trials_rate(
    tmp_path: Path,
) -> None:
    _frozen_trace(tmp_path, "a-v1-e0", [(10.0, 150), (10.0, 100), (1.0, 40)])

    assert sorted(call_rates(tmp_path / "frozen" / "a-v1-e0" / "trace.jsonl")) == [10.0, 15.0]
