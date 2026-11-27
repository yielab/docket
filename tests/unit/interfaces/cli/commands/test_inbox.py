"""``docket inbox``: renders `operator.inbox.build_inbox`, owns the on-disk cursor and puts the
exact `docket task ...` command on every item. `INBOX_CURSOR_FILE` is not one of
`tests/conftest.py`'s autouse-isolated paths, so every test repoints it explicitly.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tests.support.pods import seed_lead_implementer_pod as _seed
from tests.support.tasks import pregrant as _pregrant
from tests.support.tasks import put_task, put_tasks, task
from typer.testing import CliRunner

from docket.governance import approval as _approval
from docket.interfaces.cli.app import app as _app
from docket.interfaces.cli.commands import inbox as _inbox_module
from docket.kernel.home import current_home
from docket.kernel.operator_contract import Option, QuestionPart, QuestionV11, Recommendation
from docket.platform import store as _store
from docket.tasks.application import escalations as _escalations

SUBJECT = "docket.interfaces.cli.commands.inbox"

runner = CliRunner()


_SCHEMA = {"type": "object", "properties": {"note": {"type": "string"}}}


def _question(
    task_id: str, qid: str, message: str, *options: Option, part: QuestionPart | None = None
) -> QuestionV11:
    return QuestionV11(
        id=qid,
        task_id=task_id,
        pod="demo",
        step="lead",
        message=message,
        requested_schema=_SCHEMA,
        created_at="2026-09-28T00:00:00Z",
        kind="clarification",
        options=list(options),
        part=part,
    )


def _inbox(*args: str) -> Any:
    return runner.invoke(_app, ["inbox", *args])


class TestHumanView:
    def test_a_waiting_input_task_prints_its_question_options_and_answer_command(
        self, tmp_path: Path
    ) -> None:
        with _seed(tmp_path):
            question = _question(
                "task-q",
                "q-1",
                "Where is README.md?",
                Option(id="opt1", label="Root", description="At the root."),
                Option(id="opt2", label="Search", description="Search."),
            )
            question.recommendation = Recommendation(option_id="opt2", rationale="safer")
            put_task("demo", task(id="task-q", status="waiting_input"))
            _escalations.open_for_question(question, kind="consult", role="lead", caused_by="lead")

            out = _inbox("--peek").output

            assert "Q: Where is README.md?" in out
            assert "opt2 (Search) (recommended)" in out
            assert "docket task answer task-q --option opt2" in out

    def test_a_multi_part_consult_prints_every_pending_question_with_its_own_answer(
        self, tmp_path: Path
    ) -> None:
        with _seed(tmp_path):
            put_task("demo", task(id="task-p", status="waiting_input"))
            opened = [
                _escalations.open_for_question(
                    _question(
                        "task-p",
                        f"q-{n}",
                        f"Question {n}?",
                        Option(id="redis", label="Redis", description="Redis."),
                        Option(id="sqlite", label="SQLite", description="SQLite."),
                        part=QuestionPart(index=n, count=2),
                    ),
                    kind="consult",
                    role="lead",
                    caused_by="lead",
                )
                for n in (1, 2)
            ]

            out = _inbox("--peek").output

            first, second = opened[0].id, opened[1].id
            assert out.index("Q 1/2: Question 1?") < out.index("Q 2/2: Question 2?")
            assert f"docket task answer {first} --option redis" in out
            assert f"docket task answer {second} --option redis" in out
            assert out.index(first) < out.index("Q 2/2")
            assert out.count("options: redis (Redis), sqlite (SQLite)") == 2
            assert "docket task answer task-p" not in out

    def test_a_one_part_consult_prints_exactly_as_a_plain_question(self, tmp_path: Path) -> None:
        with _seed(tmp_path):
            put_task("demo", task(id="task-s", status="waiting_input"))
            _escalations.open_for_question(
                _question(
                    "task-s",
                    "q-s",
                    "Only one?",
                    Option(id="yes", label="Yes", description="Yes."),
                    part=QuestionPart(index=1, count=1),
                ),
                kind="consult",
                role="lead",
                caused_by="lead",
            )

            out = _inbox("--peek").output

            assert (
                "    Q: Only one?\n"
                "    options: yes (Yes)\n"
                "    answer: docket task answer task-s --option yes\n"
            ) in out

    def test_a_multi_line_question_indents_every_continuation_line(self, tmp_path: Path) -> None:
        with _seed(tmp_path):
            question = _question(
                "task-m",
                "q-2",
                "First line?\nSecond line.\nThird line.",
                Option(id="opt1", label="Root", description="At the root."),
            )
            put_task("demo", task(id="task-m", status="waiting_input"))
            _escalations.open_for_question(question, kind="consult", role="lead", caused_by="lead")

            out = _inbox("--peek").output

            assert "    Q: First line?\n       Second line.\n       Third line.\n" in out
            assert not any(
                ln and not ln.startswith(" ") and "line" in ln for ln in out.splitlines()
            )

    def test_a_held_approval_prints_the_whole_command_and_both_decisions(
        self, tmp_path: Path
    ) -> None:
        with _seed(tmp_path):
            action = "tool call 'bash': git push origin production --force-with-lease " + "x" * 300
            token = _approval.approval_create(
                "demo", "implementer", action, context={"tool": "bash", "parked": True}
            )
            put_task("demo", task(id="task-a", status="waiting_approval"))
            _escalations.open_for_approval(
                token, kind="approval", task_id="task-a", caused_by="call-1"
            )

            out = _inbox("--peek").output

            assert "    asks: " + action in out
            assert "docket task answer task-a --option approve_once" in out
            assert "docket task answer task-a --option deny" in out
            assert token not in out


class TestSectionOrderAndWrapping:
    def test_the_sections_run_needs_you_failed_running_done(self, tmp_path: Path) -> None:
        with _seed(tmp_path):
            put_tasks(
                "demo",
                task(id="t-wait", status="waiting_input"),
                task(id="t-fail", status="failed", reason="boom"),
                task(id="t-run", status="running"),
                task(id="t-done", status="done", completed_at="2026-09-28T01:00:00+00:00"),
            )

            out = _inbox("--peek").output

            order = [out.index(name) for name in ("Needs you", "Failed", "Running", "Done")]
            assert order == sorted(order)

    def test_a_long_title_wraps_under_the_column_where_the_text_starts(self) -> None:
        from rich.text import Text

        head = _inbox_module._head("t-1", "demo", "alpha beta gamma delta epsilon", width=33)

        lines = Text.from_markup(head).plain.split("\n")
        assert lines[0].startswith("  t-1  demo  alpha")
        assert len(lines) > 1
        assert all(ln.startswith(" " * 13) and not ln.startswith(" " * 14) for ln in lines[1:])
        assert all(len(ln) <= 33 for ln in lines)

    def test_a_short_title_is_one_line(self) -> None:
        from rich.text import Text

        head = _inbox_module._head("t-1", "demo", "do the thing", width=80)

        assert Text.from_markup(head).plain == "  t-1  demo  do the thing"


class TestFailedView:
    _ID = "task-72c18ef7-3d2d-445e-9607-77b03da61274"
    _REASON = "implementer hop failed: exceeded wall_clock_timeout_s=300.0"

    def _fail(self, unanswered: int) -> None:
        put_task("demo", task(id=self._ID, status="failed", reason=self._REASON))
        for n in range(unanswered):
            token = _approval.approval_create(
                "demo", "implementer", f"tool call 'bash': rm {n}", context={"tool": "bash"}
            )
            opened = _escalations.open_for_approval(
                token, kind="approval", task_id=self._ID, caused_by=f"call-{n}"
            )
            assert _store.settle_escalation(opened.id, "expired")

    def test_the_header_is_lowercase_and_the_item_is_short_id_pod_text(
        self, tmp_path: Path
    ) -> None:
        with _seed(tmp_path):
            self._fail(0)

            lines = _inbox("--peek").output.splitlines()

            assert lines[1] == "docket - inbox"
            assert "  task-72c18ef7-3d2d  demo  do the thing" in lines
            assert "    next: docket task retry task-72c18ef7-3d2d" in lines
            assert self._ID not in "\n".join(lines)

    def test_a_task_that_failed_after_unanswered_approvals_says_so(self, tmp_path: Path) -> None:
        with _seed(tmp_path):
            self._fail(3)

            out = _inbox("--peek").output

            assert (
                "    why: 3 approvals went unanswered, then the turn ran out of time "
                "(300s, turnTimeoutS)"
            ) in out

    def test_one_unanswered_approval_is_singular(self, tmp_path: Path) -> None:
        with _seed(tmp_path):
            self._fail(1)

            assert "why: 1 approval went unanswered, then " in _inbox("--peek").output

    def test_a_failure_with_no_approvals_is_just_its_reason(self, tmp_path: Path) -> None:
        with _seed(tmp_path):
            self._fail(0)

            assert f"    why: {self._REASON}\n" in _inbox("--peek").output

    def test_json_keeps_the_full_id_and_command(self, tmp_path: Path) -> None:
        with _seed(tmp_path):
            self._fail(2)

            item = json.loads(_inbox("--json", "--peek").stdout)["failed"][0]

            assert item["id"] == self._ID
            assert item["command"] == f"docket task retry {self._ID}"


class TestDecidedView:
    def _decide(self) -> None:
        question = QuestionV11(
            id="q-9",
            task_id="task-d",
            pod="demo",
            step="implementer",
            message="Which store?",
            requested_schema=_SCHEMA,
            created_at="2026-09-28T00:00:00Z",
            kind="decision",
            options=[
                Option(id="redis", label="Redis", description="fast"),
                Option(id="sqlite", label="SQLite", description="simple"),
            ],
            recommendation=Recommendation(option_id="sqlite", rationale="fewer services"),
        )
        _escalations.decided_consult(question, role="implementer", option_id="sqlite")

    def test_a_decision_the_pod_took_alone_is_printed_under_done(self, tmp_path: Path) -> None:
        with _seed(tmp_path):
            self._decide()

            out = _inbox("--peek").output

            assert "Done" in out and "decided consult" in out
            assert "sqlite" in out and "task-d" in out
            assert "Nothing needs you." not in out

    def test_json_carries_the_decisions_under_decided(self, tmp_path: Path) -> None:
        with _seed(tmp_path):
            self._decide()

            body = json.loads(_inbox("--json", "--peek").stdout)

            (decided,) = body["decided"]
            assert (decided["kind"], decided["state"], decided["task"]) == (
                "consult",
                "decided",
                "task-d",
            )


class TestJsonView:
    def test_items_carry_state_and_command_and_no_escape_codes(self, tmp_path: Path) -> None:
        with _seed(tmp_path):
            put_tasks(
                "demo",
                task(id="t-done", status="done", completed_at="2026-09-28T01:00:00+00:00"),
                task(id="t-failed", status="failed", reason="boom"),
            )

            result = _inbox("--json", "--peek")

            assert "\x1b" not in result.stdout
            body = json.loads(result.stdout)
            assert set(body) == {
                "needsYou",
                "failed",
                "doneSince",
                "running",
                "next",
                "escalations",
            }
            assert body["doneSince"][0]["state"] == "done"
            assert body["failed"][0]["command"] == "docket task retry t-failed"

    def test_a_granted_task_is_approved_ready_and_points_at_run(self, tmp_path: Path) -> None:
        with _seed(tmp_path):
            put_task("demo", task(id="t-ok"))
            _pregrant("demo", "t-ok")

            body = json.loads(_inbox("--json", "--peek").stdout)

            item = body["needsYou"][0]
            assert item["state"] == "approved_ready"
            assert item["command"] == "docket run --pod demo"

    def test_a_plain_pending_task_is_not_listed(self, tmp_path: Path) -> None:
        with _seed(tmp_path):
            put_task("demo", task(id="t-new"))
            assert json.loads(_inbox("--json", "--peek").stdout)["needsYou"] == []


class TestUsage:
    def test_an_unknown_flag_exits_2(self, tmp_path: Path) -> None:
        with _seed(tmp_path):
            result = _inbox("--bogus")
            assert result.exit_code == 2
            assert "--bogus" in result.output


class TestCursor:
    def test_a_plain_call_advances_it_and_a_repeat_shows_no_done_item(self, tmp_path: Path) -> None:
        with _seed(tmp_path):
            put_task("demo", task(id="t1", status="done", completed_at="2026-09-28T01:00:00+00:00"))

            first = json.loads(_inbox("--json").stdout)
            second = json.loads(_inbox("--json").stdout)

            assert [t["id"] for t in first["doneSince"]] == ["t1"]
            assert second["doneSince"] == []
            assert (
                _store.read_json(current_home().inbox_cursor_file)["since"]
                == "2026-09-28T01:00:00+00:00"
            )

    def test_peek_and_explicit_since_leave_no_cursor(self, tmp_path: Path) -> None:
        with _seed(tmp_path):
            put_task("demo", task(id="t1", status="done", completed_at="2026-09-28T01:00:00+00:00"))

            _inbox("--json", "--peek")
            body = json.loads(_inbox("--json", "--since", "2026-09-28T05:00:00+00:00").stdout)

            assert body["doneSince"] == []
            assert not current_home().inbox_cursor_file.exists()


class TestEscalations:
    def _park(self, **question: Any) -> QuestionV11:
        queued = _question(
            "task-q",
            "q-esc",
            "Where is README.md?",
            Option(id="opt1", label="Root", description="At the root."),
            Option(id="opt2", label="Search", description="Search."),
        )
        queued.recommendation = Recommendation(option_id="opt2", rationale="safer")
        put_task("demo", task(id="task-q", status="waiting_input", question=queued))
        _escalations.open_for_question(queued, kind="consult", role="lead", caused_by="c1")
        return queued

    def test_the_answer_line_names_the_recommended_option(self, tmp_path: Path) -> None:
        with _seed(tmp_path):
            self._park()

            out = _inbox("--peek").output

            assert "Q: Where is README.md?" in out
            assert "opt1 (Root)" in out and "opt2 (Search) (recommended)" in out
            assert "answer: docket task answer task-q --option opt2" in out
            assert "decline" not in out

    def test_the_json_carries_the_view_and_the_surfaces_own_command(self, tmp_path: Path) -> None:
        with _seed(tmp_path):
            self._park()

            body = json.loads(_inbox("--json", "--peek").stdout)

            (escalation,) = body["escalations"]
            assert escalation["kind"] == "consult" and escalation["state"] == "pending"
            assert escalation["affordances"]["options"] == ["opt1", "opt2", "decline"]
            assert escalation["command"] == "docket task answer task-q"
            assert "command" not in escalation["affordances"]
            assert body["needsYou"][0]["command"] == "docket task answer task-q"

    def test_a_pending_approval_escalation_points_at_answer_by_its_id(self, tmp_path: Path) -> None:
        with _seed(tmp_path):
            token = _approval.approval_create("demo", "implementer", "bash: rm -rf build")
            escalation = _escalations.open_for_approval(
                token, kind="approval", task_id="", caused_by="c1"
            )

            body = json.loads(_inbox("--json", "--peek").stdout)

            assert body["escalations"][0]["command"] == (
                f"docket task answer {escalation.id} --option approve_once"
            )
