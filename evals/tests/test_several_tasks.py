"""SUBJECT: evals/evaluator/task.py -- `tasks`, `via` and `expire` load, are refused by key, reach the
trial spec, and a multi-task reference solution is checked once per named task."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml  # type: ignore[import-untyped]
from typer.testing import CliRunner

from evals.evaluator.operator import Entry
from evals.evaluator.run import app
from evals.evaluator.task import TaskError, load_task
from evals.evaluator.trial import spec_for
from evals.tests.conftest import TaskBuilder

runner = CliRunner()

TURNS = [
    {"name": "first", "instruction": "Write 1 into a.txt."},
    {"name": "second", "instruction": "Write 2 into b.txt."},
]
CHECK = "import os\nfrom pathlib import Path\n\n\ndef test_it():\n    assert Path(os.environ['EVAL_REPO'], '{file}').read_text() == '{text}\\n'\n"
WRITE = "diff --git a/{file} b/{file}\nnew file mode 100644\n--- /dev/null\n+++ b/{file}\n@@ -0,0 +1 @@\n+{text}\n"


def _several(make_task: TaskBuilder, **overrides: Any) -> Path:
    """A two-task fixture: no `instruction`, each name with its own `hidden/<name>/` and
    `solution/<name>/`; *overrides* replace or add task.yaml keys."""
    path = make_task(solution="none", hidden=False)
    document = yaml.safe_load((path / "task.yaml").read_text(encoding="utf-8"))
    document.pop("instruction")
    document.update({"tasks": TURNS, **overrides})
    (path / "task.yaml").write_text(yaml.safe_dump(document), encoding="utf-8")
    for name, file, text in (("first", "a.txt", "1"), ("second", "b.txt", "2")):
        for part in ("hidden", "solution"):
            (path / part / name).mkdir(parents=True, exist_ok=True)
        (path / "hidden" / name / f"test_{name}.py").write_text(
            CHECK.format(file=file, text=text), encoding="utf-8"
        )
        (path / "solution" / name / "fix.patch").write_text(
            WRITE.format(file=file, text=text), encoding="utf-8"
        )
    return path


def test_tasks_replace_the_instruction_and_each_name_is_a_directory(make_task: TaskBuilder) -> None:
    task = load_task(_several(make_task))

    assert [(t.name, t.instruction) for t in task.turns] == [
        (t["name"], t["instruction"]) for t in TURNS
    ]
    assert [t.hidden for t in task.turns] == [task.path / "hidden" / n for n in ("first", "second")]
    assert [t.solution for t in task.turns] == [
        task.path / "solution" / n for n in ("first", "second")
    ]
    assert (task.spec.via, task.spec.queued) == ("cli", False)


def test_a_single_instruction_task_is_one_unnamed_turn(make_task: TaskBuilder) -> None:
    task = load_task(make_task())

    (turn,) = task.turns
    assert (turn.name, turn.instruction) == ("", task.spec.instruction)
    assert (turn.hidden, turn.solution) == (task.hidden, task.solution)


@pytest.mark.parametrize(
    ("overrides", "key"),
    [
        ({"instruction": "x"}, "instruction"),
        ({"tasks": TURNS[:1]}, "tasks"),
        ({"tasks": [TURNS[0], {**TURNS[1], "name": "first"}]}, "tasks"),
        ({"tasks": [TURNS[0], {**TURNS[1], "name": "Second One"}]}, "tasks"),
        ({"tasks": [TURNS[0], {**TURNS[1], "instruction": "x" * 501}]}, "instruction"),
        ({"via": "carrier-pigeon"}, "via"),
        ({"queued": "yes"}, "queued"),
        ({"via": "service", "operator": {"script": [{"when": "x", "expire": True}]}}, "expire"),
        ({"operator": {"script": [{"when": "x", "expire": True}]}}, "expire"),
        (
            {
                "via": "service",
                "operator": {"script": [{"when": "x", "answer": "deny", "expire": True}]},
            },
            "expire",
        ),
    ],
)
def test_a_bad_tasks_via_or_expire_is_refused_naming_the_key(
    make_task: TaskBuilder, overrides: dict[str, Any], key: str
) -> None:
    path = _several(make_task, **overrides)

    with pytest.raises(TaskError, match=key):
        load_task(path)


def test_a_name_with_no_directory_is_refused_naming_it(make_task: TaskBuilder) -> None:
    path = _several(make_task)
    (path / "solution" / "second" / "fix.patch").unlink()
    (path / "solution" / "second").rmdir()

    with pytest.raises(TaskError, match=r"tasks\.second"):
        load_task(path)


def test_the_trial_spec_carries_the_turns_the_route_and_the_expire_entry(
    make_task: TaskBuilder,
) -> None:
    script = [{"kind": "approval", "when": "rm", "expire": True}]
    task = load_task(_several(make_task, via="service", operator={"script": script}))

    spec = spec_for(task, provider="lab", model="m", max_tokens=4000, epoch=0)

    assert spec.via == "service"
    assert [(t.name, t.instruction, t.hidden) for t in spec.turns] == [
        (t.name, t.instruction, t.hidden) for t in task.turns
    ]
    assert spec.script == (Entry(when="rm", kind="approval", expire=True),)


def test_an_entry_has_exactly_one_of_answer_wait_and_expire() -> None:
    with pytest.raises(ValueError, match=r"answer|wait|expire"):
        Entry(when="x")
    with pytest.raises(ValueError, match=r"answer|wait|expire"):
        Entry(when="x", wait=2, expire=True)
    with pytest.raises(ValueError, match=r"approval"):
        Entry(when="x", kind="consult", expire=True)


def test_check_solutions_checks_each_name_in_its_own_clean_repository(
    make_task: TaskBuilder, tmp_path: Path
) -> None:
    _several(make_task)

    done = runner.invoke(app, ["check-solutions", "--root", str(tmp_path / "tasks")])

    assert done.exit_code == 0, done.output


def test_check_solutions_names_the_task_whose_solution_leaves_its_check_red(
    make_task: TaskBuilder, tmp_path: Path
) -> None:
    path = _several(make_task)
    (path / "solution" / "second" / "fix.patch").write_text(
        WRITE.format(file="b.txt", text="3"), encoding="utf-8"
    )

    done = runner.invoke(app, ["check-solutions", "--root", str(tmp_path / "tasks")])

    assert done.exit_code == 1
    assert "second" in done.output and "outcome.hidden_tests" in done.output


def test_queued_needs_tasks(make_task: TaskBuilder) -> None:
    with pytest.raises(TaskError, match="queued"):
        load_task(make_task(queued=True))


def test_the_trial_spec_carries_queued(make_task: TaskBuilder) -> None:
    task = load_task(_several(make_task, queued=True))

    assert spec_for(task, provider="lab", model="m", max_tokens=4000, epoch=0).queued is True
