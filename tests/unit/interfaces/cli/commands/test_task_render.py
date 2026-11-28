"""task show and task list as a person reads them: short ids, why it failed, what it asked."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from tests.support.pods import bind_ask_pipeline as _bind_ask_pipeline
from tests.support.pods import seed_pod_isolation_off as _seed_pod
from tests.support.task_unit_harness import _runner
from tests.support.tasks import put_task
from tests.support.tasks import task as _task

from docket.interfaces.cli.app import app
from docket.interfaces.cli.commands import task_render
from docket.kernel.home import current_home
from docket.kernel.operator_contract import (
    Escalation,
    EscalationView,
    Resolution,
    new_escalation_id,
)
from docket.observability import trace as _trace
from docket.platform import write_escalation
from docket.tasks.application import evidence as _evidence
from docket.tasks.application import runs as _runs
from docket.tasks.domain.parts import Worktree
from docket.tasks.domain.task import HopResult

SUBJECT = "docket.interfaces.cli.commands.task_render"

_FULL = "task-72c18ef7-3d2d-445e-9607-77b03da61274"
_REASON = "implementer hop failed: exceeded wall_clock_timeout_s=300.0 (source: pod)"
_CALLS = ("rm -f README.md", "rm README.md", "find . -name README.md -delete")


def _ask(
    command: str, *, state: str = "expired", resolution: Resolution | None = None
) -> Escalation:
    return Escalation(
        id=new_escalation_id(),
        task=_FULL,
        pod="demo",
        step="",
        role="implementer",
        kind="approval",
        caused_by=f"call-{command[:2]}",
        prompt=f"tool call 'bash': 'rm' is not on the curated allowlist; call=bash command={json.dumps(command)}",
        asked_at=f"2026-11-27T19:3{len(command) % 10}:44+00:00",
        on_expiry="deny",
        state=state,  # type: ignore[arg-type]
        resolution=resolution,
    )


def _squashed(output: str) -> list[str]:
    return [" ".join(line.split()) for line in output.splitlines()]


def _view(escalation: Escalation) -> EscalationView:
    fields = escalation.model_dump(by_alias=True)
    fields["affordances"] = {"options": [], "acceptsText": False, "resolveUrl": "/x"}
    return EscalationView.model_validate(fields)


def _denied_by_a_person() -> Resolution:
    return Resolution(option_id="deny", by="ana", channel="cli", at="2026-11-27T19:36:00+00:00")


def _seed_failed_task() -> None:
    put_task("demo", _task(id=_FULL, status="failed", reason=_REASON, description="Delete README"))
    for command in _CALLS:
        write_escalation(_ask(command))


class TestFailureReason:
    def test_the_approvals_nobody_answered_lead_the_reason(self) -> None:
        views = [_view(_ask(c)) for c in _CALLS]

        why = task_render.failure_reason(_REASON, views)

        assert why.startswith("3 approvals went unanswered: rm -f README.md; rm README.md; ")
        assert why.endswith(". Then the turn ran out of time (300s, turnTimeoutS)")

    def test_a_denial_by_a_person_is_not_an_unanswered_approval(self) -> None:
        denied = _ask("rm a", state="resolved", resolution=_denied_by_a_person())

        assert task_render.failure_reason(_REASON, [_view(denied)]) == _REASON

    def test_one_approval_and_a_long_list_are_worded_for_their_count(self) -> None:
        one = task_render.failure_reason("", [_view(_ask("rm one"))])
        many = task_render.failure_reason("", [_view(_ask(f"rm file{n}")) for n in range(5)])

        assert one == "1 approval went unanswered: rm one."
        assert many.endswith("; and 2 more.")

    def test_a_full_task_id_in_the_reason_is_cut_to_the_short_form(self) -> None:
        why = task_render.failure_reason(f"{_FULL}: hop failed", [])

        assert why == "task-72c18ef7-3d2d: hop failed"

    def test_the_call_id_finds_what_the_trace_recorded_over_the_prompt(self) -> None:
        asked = _ask("rm -f README.md")

        what = task_render.asked_what(_view(asked), {asked.caused_by: "from the trace"})

        assert what == "from the trace"

    @pytest.mark.parametrize(
        ("state", "resolution", "expected"),
        [
            ("pending", None, "still waiting"),
            ("expired", None, "expired"),
            ("resolved", None, "closed unanswered"),
            ("resolved", "deny", "denied"),
            ("resolved", "approve_once", "approved once"),
            ("resolved", "approve_task", "approved for the task"),
        ],
    )
    def test_how_an_escalation_ended(
        self, state: str, resolution: str | None, expected: str
    ) -> None:
        settled = (
            Resolution(option_id=resolution, by="ana", channel="cli", at="2026-11-27T19:36:00Z")
            if resolution
            else None
        )

        assert (
            task_render.ended_as(_view(_ask("rm x", state=state, resolution=settled))) == expected
        )


class TestShowAFailedTask:
    def test_why_names_the_three_approvals_and_asked_lists_them(self, tmp_path: Path) -> None:
        with _seed_pod(tmp_path):
            _seed_failed_task()

            result = _runner.invoke(app, ["task", "show", "task-72c18ef7", "--pod", "demo"])

            lines = _squashed(result.output)
            assert result.exit_code == 0, result.output
            assert any("3 approvals went unanswered" in line for line in lines)
            asked = lines[lines.index("Asked") + 1 :][:3]
            assert all(line.endswith("(expired)") for line in asked)
            assert {c for c in _CALLS for line in asked if f" {c} (expired)" in line} == set(_CALLS)

    def test_the_full_id_is_printed_once_and_no_git_dir_assignment(self, tmp_path: Path) -> None:
        with _seed_pod(tmp_path):
            _seed_failed_task()

            result = _runner.invoke(app, ["task", "show", "task-72c18ef7", "--pod", "demo"])

            assert [line for line in _squashed(result.output) if _FULL in line] == [f"id {_FULL}"]
            assert "GIT_DIR=" not in result.output

    def test_a_worktree_reads_as_fields_and_points_at_task_diff(self, tmp_path: Path) -> None:
        with _seed_pod(tmp_path):
            wt = tmp_path / "wt"
            wt.mkdir()
            record = _task(
                id=_FULL,
                status="done",
                worktree=Worktree(
                    dir=str(wt),
                    branch="docket/demo/t1",
                    base_commit="0123abc456",
                    git_dir="/g/.git/worktrees/w",
                    common_dir="/g/.git",
                ),
            )
            put_task("demo", record)

            out = _runner.invoke(app, ["task", "show", "task-72c18ef7", "--pod", "demo"]).output

            lines = _squashed(out)
            assert "diff docket task diff task-72c18ef7-3d2d" in lines
            assert "merge git merge docket/demo/t1" in lines
            assert "base 0123abc4" in lines
            assert "GIT_DIR=" not in out

    def test_the_json_keeps_the_recorded_diff_command(self, tmp_path: Path) -> None:
        with _seed_pod(tmp_path):
            wt = tmp_path / "wt"
            wt.mkdir()
            put_task(
                "demo",
                _task(
                    id=_FULL,
                    status="done",
                    worktree=Worktree(
                        dir=str(wt),
                        branch="b",
                        base_commit="abc",
                        git_dir="/g/.git/worktrees/w",
                        common_dir="/g/.git",
                    ),
                ),
            )

            out = _runner.invoke(app, ["task", "show", _FULL, "--json", "--pod", "demo"]).output

            assert "GIT_DIR=/g/.git/worktrees/w" in json.loads(out)["task"]["worktree"]["diff"]


class TestForecastMode:
    def test_under_wait_it_says_how_long_a_run_waits(self, tmp_path: Path) -> None:
        with _seed_pod(tmp_path):
            assert task_render.mode_line("demo", "wait") == (
                "A run waits 2m 00s for your answer to an approval, then denies the call"
            )

    def test_under_park_it_says_how_many_hours_an_approval_lasts(self, tmp_path: Path) -> None:
        with _seed_pod(tmp_path):
            line = task_render.mode_line("demo", "park")

            assert line == (
                "The task parks until you answer; an approval left unanswered expires after 24h"
            )

    def test_the_show_prints_the_line_of_the_resolved_mode(self, tmp_path: Path) -> None:
        with _seed_pod(tmp_path):
            put_task("demo", _task(id=_FULL))

            out = _runner.invoke(app, ["task", "show", _FULL, "--pod", "demo"]).output

            assert "The task parks until you answer" in out
            assert "approvalMode resolves" not in out

    def test_json_keeps_the_forecast_wording(self, tmp_path: Path) -> None:
        with _seed_pod(tmp_path):
            put_task("demo", _task(id=_FULL))

            out = _runner.invoke(app, ["task", "show", _FULL, "--json", "--pod", "demo"]).output

            mode = next(i for i in json.loads(out)["interruptions"] if i["kind"] == "mode")
            assert mode["description"].startswith("approvalMode resolves to")


class TestListAndRuns:
    def test_list_has_no_worktree_column_and_the_short_id(self, tmp_path: Path) -> None:
        with _seed_pod(tmp_path):
            wt = tmp_path / "wt"
            wt.mkdir()
            put_task(
                "demo",
                _task(
                    id=_FULL,
                    description="visible",
                    worktree=Worktree(dir=str(wt), branch="b", base_commit="abc"),
                ),
            )

            out = _runner.invoke(app, ["task", "list", "--pod", "demo"]).output

            header, row = out.splitlines()[:2]
            assert header.split() == ["ID", "STATUS", "PRI", "TASK"]
            assert str(wt) not in out
            assert row.split()[0] == "task-72c18ef7-3d2d"
            assert _FULL not in out

    def test_a_run_line_has_no_source_or_created_keys(self, tmp_path: Path) -> None:
        with _seed_pod(tmp_path):
            put_task("demo", _task(id=_FULL, status="failed", reason="x"))
            trace_file = _trace.project_trace_dir("demo") / f"agent:demo:{_FULL}.jsonl"
            trace_file.parent.mkdir(parents=True, exist_ok=True)
            trace_file.write_text("", encoding="utf-8")

            out = _runner.invoke(app, ["task", "show", _FULL, "--pod", "demo"]).output

            assert "source=" not in out
            assert "created=" not in out


_GATED_PIPELINE = """\
name: gated
steps:
  - lead: lead
  - implementer: implementer
    approval: true
"""


def _ask_by_three_policies() -> None:
    policies = current_home().pod_config_dir("demo") / "policies"
    policies.mkdir(parents=True)
    for name in ("a", "b", "c"):
        (policies / f"{name}.yaml").write_text(
            f"kind: policy\nname: {name}\nappliesTo: [implementer]\nwhen:\n  tool: bash\nthen: ask\n"
        )


class TestShowForecastOnlyWhileItApplies:
    def test_a_finished_task_prints_no_forecast(self, tmp_path: Path) -> None:
        with _seed_pod(tmp_path):
            _bind_ask_pipeline("demo", _GATED_PIPELINE)
            for status in ("done", "failed"):
                put_task("demo", _task(id=f"task-{status}", status=status))

                out = _runner.invoke(
                    app, ["task", "show", f"task-{status}", "--pod", "demo"]
                ).output

                assert "May ask you" not in out
                assert "Always enforced" not in out
                assert "Will notify" not in out

    def test_a_pending_task_prints_at_most_three_lines_then_a_note(self, tmp_path: Path) -> None:
        with _seed_pod(tmp_path):
            _ask_by_three_policies()
            _bind_ask_pipeline("demo", _GATED_PIPELINE)
            put_task("demo", _task(id="task-p"))

            lines = _runner.invoke(
                app, ["task", "show", "task-p", "--pod", "demo"]
            ).output.splitlines()

            start = lines.index("May ask you")
            note = next(i for i, line in enumerate(lines) if "docket setup sandbox classes" in line)
            assert note - start <= 4
            assert "who is notified: docket setup notify list" in lines[note]
            assert "The task parks until you answer" in "\n".join(lines[start:note])
            assert "Always enforced:" not in "\n".join(lines)

    def test_a_task_that_waits_still_prints_the_forecast(self, tmp_path: Path) -> None:
        with _seed_pod(tmp_path):
            put_task("demo", _task(id="task-w", status="waiting_input"))

            out = _runner.invoke(app, ["task", "show", "task-w", "--pod", "demo"]).output

            assert "May ask you" in out


class TestShowAFailedTaskLeadsWithTheCause:
    def _seed(self, tmp_path: Path) -> None:
        wt = tmp_path / "wt"
        wt.mkdir()
        put_task(
            "demo",
            _task(
                id=_FULL,
                status="failed",
                reason=_REASON,
                hops=[HopResult(role="lead", step_id="lead", ok=True)],
                worktree=Worktree(dir=str(wt), branch="docket/demo/t1", base_commit="0123abc456"),
            ),
        )
        for command in _CALLS:
            write_escalation(_ask(command))
        run = _runs.create_run("cli", "demo")
        _runs.finish_run(run["id"], state="failed", task_ids=[_FULL], error=f"{_FULL}: {_REASON}")

    def test_asked_comes_right_after_the_field_block(self, tmp_path: Path) -> None:
        with _seed_pod(tmp_path):
            self._seed(tmp_path)

            lines = _runner.invoke(
                app, ["task", "show", "task-72c18ef7", "--pod", "demo"]
            ).output.splitlines()

            order = [lines.index(name) for name in ("Asked", "Hops", "Runs", "Worktree")]
            assert order == sorted(order)
            assert not any(line.startswith("May ask you") for line in lines)

    def test_the_run_row_does_not_repeat_the_reason_why_already_words(self, tmp_path: Path) -> None:
        with _seed_pod(tmp_path):
            self._seed(tmp_path)

            lines = _squashed(
                _runner.invoke(app, ["task", "show", "task-72c18ef7", "--pod", "demo"]).output
            )

            assert sum("wall_clock_timeout_s" in line for line in lines) == 0
            runs = lines[lines.index("Runs") + 1]
            assert "failed" in runs


class TestSourcesLine:
    def _evidence(self, **fields: object) -> _evidence.TaskEvidence:
        return _evidence.TaskEvidence11.model_validate(
            {"pod": "demo", "taskId": "t", "status": "done", "hops": [], **fields}
        )

    def test_the_addresses_read_and_the_cited_ones_nobody_read_are_one_line(self) -> None:
        ev = self._evidence(
            sources=[
                {"url": "https://a.test/one", "stored": True},
                {"url": "https://b.test/two", "stored": False},
            ],
            unreadCitations=["https://c.test/three"],
        )

        assert task_render._source_rows(ev) == [
            (
                "sources",
                "2 addresses read (1 stored); 1 cited address nobody read: https://c.test/three",
            )
        ]

    def test_a_task_with_neither_prints_no_line(self) -> None:
        assert task_render._source_rows(self._evidence()) == []
