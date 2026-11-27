"""``docket status``: one pod's tasks, tokens, outcomes and last run, or every pod with --all."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from tests.support.pods import seed_lead_implementer_pod as _seed
from tests.support.tasks import pregrant as _pregrant
from tests.support.tasks import put_task, put_tasks, task
from typer.testing import CliRunner

from docket.agent.ports import UsageReport, UsageTotals
from docket.hops.application.driver import DocketDriver
from docket.interfaces.cli.app import app as _app
from docket.interfaces.cli.commands import status as _status
from docket.kernel.home import current_home
from docket.sandbox.launch import Launcher

SUBJECT = "docket.interfaces.cli.commands.status"

runner = CliRunner()


def _tasks(project: str, *statuses: str) -> None:
    put_tasks(project, *(task(status=s) for s in statuses))


def _trace(project: str, name: str, status: str) -> None:
    d = current_home().traces_dir / project
    d.mkdir(parents=True, exist_ok=True)
    events = [
        {"event_type": "session_start", "ts": "2026-10-01T10:00:00Z", "agent_role": "lead"},
        {
            "event_type": "session_end",
            "ts": "2026-10-01T10:00:05Z",
            "agent_role": "lead",
            "payload": {"status": status},
        },
    ]
    (d / f"{name}.jsonl").write_text("\n".join(json.dumps(e) for e in events) + "\n")


def _json(*args: str) -> Any:
    result = runner.invoke(_app, ["status", *args, "--json"])
    assert result.exit_code == 0, result.output
    return json.loads(result.stdout)


def _field(out: str, label: str) -> str:
    """The value of the `ui.fields` row named *label* in the printed status."""
    line = next(ln for ln in out.splitlines() if ln.startswith(f"  {label} "))
    return line.strip()[len(label) :].strip()


class TestTheSandboxIsAField:
    def test_off_is_a_field_in_error_and_one_attention_line_follows_the_fields(
        self, tmp_path: Path, bind_launcher: Callable[..., Launcher]
    ) -> None:
        with _seed(tmp_path):
            bind_launcher(landlock=True)

            lines = runner.invoke(_app, ["status", "--pod", "demo"]).output.splitlines()
            first = next(ln for ln in lines if ln.strip())
            service = next(i for i, ln in enumerate(lines) if ln.startswith("  service"))
            warning = next(i for i, ln in enumerate(lines) if ln.startswith("! Sandbox off"))

            assert first == "docket - pod demo"
            assert _field("\n".join(lines), "sandbox") == "off"
            assert [ln.split()[0] for ln in lines if ln.startswith("  ")][-2:] == [
                "sandbox",
                "service",
            ]
            assert warning > service
            assert lines[warning].endswith("- docket setup sandbox on")
            assert not any(ln.startswith("Sandbox") for ln in lines)

    def test_on_reads_its_backend_and_network_and_no_sandbox_warning_follows(
        self, tmp_path: Path, bind_launcher: Callable[..., Launcher]
    ) -> None:
        from tests.support.home import record_isolation_on

        with _seed(tmp_path) as home:
            record_isolation_on(home)
            bind_launcher(landlock=True)

            out = runner.invoke(_app, ["status", "--pod", "demo"]).output

            assert _field(out, "sandbox") == "on (landlock, network none)"
            assert "Sandbox off" not in out

    def test_all_prints_the_machines_attention_once_after_the_table(
        self, tmp_path: Path, bind_launcher: Callable[..., Launcher]
    ) -> None:
        with _seed(tmp_path):
            bind_launcher(landlock=True)

            out = runner.invoke(_app, ["status", "--all"]).output

            assert out.lstrip().startswith("docket - pods")
            assert out.index("POD") < out.index("! Sandbox off")
            assert out.count("Sandbox off") == 1
            assert not any(ln.startswith("Sandbox") for ln in out.splitlines())


class TestTheConsoleOnlyNoticeNeedsATaskThatWaits:
    def test_a_failed_task_adds_it_and_a_quiet_pod_does_not(self, tmp_path: Path) -> None:
        with _seed(tmp_path):
            quiet = runner.invoke(_app, ["status", "--pod", "demo"]).output
            _tasks("demo", "failed")
            failed = runner.invoke(_app, ["status", "--pod", "demo"]).output

            assert "Nothing notifies you" not in quiet
            assert "! Nothing notifies you beyond this console" in failed

    def test_a_waiting_task_adds_it(self, tmp_path: Path) -> None:
        with _seed(tmp_path):
            _tasks("demo", "waiting_approval")

            assert "Nothing notifies you" in runner.invoke(_app, ["status", "--pod", "demo"]).output


class TestTheBudgetField:
    def _spent(self, monkeypatch: pytest.MonkeyPatch, tokens: int) -> None:
        monkeypatch.setattr(
            DocketDriver,
            "usage",
            lambda self, agent_id: UsageReport(
                totals=UsageTotals(input_tokens=tokens, output_tokens=0)
            ),
        )

    def test_a_cap_shows_a_ten_of_twenty_bar_the_percent_and_the_counted_figures(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from docket.teams import fleet as _fleet

        with _seed(tmp_path):
            _fleet.meta_set("demo-lead", "budgetTokens", 1000)
            self._spent(monkeypatch, 250)

            out = runner.invoke(_app, ["status", "--pod", "demo"]).output

            assert _field(out, "budget") == "[##########..........] 50% · 500 of 1k"
            labels = [ln.split()[0] for ln in out.splitlines() if ln.startswith("  ")]
            assert labels.index("tokens") + 1 == labels.index("budget")

    def test_no_cap_has_no_budget_field_and_json_is_unchanged(self, tmp_path: Path) -> None:
        with _seed(tmp_path):
            out = runner.invoke(_app, ["status", "--pod", "demo"]).output

            assert not any(ln.startswith("  budget ") for ln in out.splitlines())
            assert "budget" not in _json("--pod", "demo")


def _dollar_keys(node: Any) -> set[str]:
    """Every key anywhere in *node* that names a cost or a dollar."""
    if isinstance(node, dict):
        own = {k for k in node if "cost" in k.lower() or "usd" in k.lower()}
        return own | {k for v in node.values() for k in _dollar_keys(v)}
    if isinstance(node, list):
        return {k for v in node for k in _dollar_keys(v)}
    return set()


class TestNoDollars:
    def test_a_pods_json_usage_is_the_two_measured_token_counts(self, tmp_path: Path) -> None:
        with _seed(tmp_path):
            body = _json("--pod", "demo")
            assert set(body["usage"]) == {"input", "output"}
            assert _dollar_keys(body) == set()

    def test_the_fleet_json_names_no_cost_or_dollar_key(self, tmp_path: Path) -> None:
        with _seed(tmp_path):
            assert _dollar_keys(_json("--all")) == set()

    def test_the_human_tokens_row_carries_no_dollar_and_no_estimate(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        with _seed(tmp_path):
            monkeypatch.setattr(
                DocketDriver,
                "usage",
                lambda self, agent_id: UsageReport(
                    totals=UsageTotals(input_tokens=50_000, output_tokens=25_000)
                ),
            )
            out = runner.invoke(_app, ["status", "--pod", "demo"]).output
            row = _field(out, "tokens")
            assert row == "100k in · 50k out"
            assert "$" not in row and "est." not in row


class TestCurrentPod:
    def test_a_scripted_trace_of_one_done_and_two_failed_reads_1_2_0(self, tmp_path: Path) -> None:
        with _seed(tmp_path):
            _trace("demo", "a", "done")
            _trace("demo", "b", "failed")
            _trace("demo", "c", "failed")

            out = runner.invoke(_app, ["status", "--pod", "demo"]).output

            assert _field(out, "finished").startswith("1 done · 2 failed")
            body = _json("--pod", "demo")
            assert body["outcomes"]["failure"] == 2

    def test_json_carries_tasks_usage_last_run_and_the_start_flag(self, tmp_path: Path) -> None:
        with _seed(tmp_path):
            _tasks("demo", "pending", "failed", "done")

            body = _json("--pod", "demo")

            assert body["tasks"]["pending"] == 1 and body["tasks"]["failed"] == 1
            assert set(body["usage"]) == {"input", "output"}
            assert body["lastRun"] is None
            assert body["running"] is False

    def test_approved_ready_counts_a_granted_pending_task(self, tmp_path: Path) -> None:
        with _seed(tmp_path):
            put_task("demo", task(id="t-ok"))
            _pregrant("demo", "t-ok")
            assert _json("--pod", "demo")["tasks"]["approvedReady"] == 1

    def test_start_is_running_when_a_process_holds_the_pid_file_lock(self, tmp_path: Path) -> None:
        import fcntl
        import os

        with _seed(tmp_path) as home:
            fd = os.open(home / "state" / "serve.pid", os.O_RDWR | os.O_CREAT, 0o600)
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                os.write(fd, f"{os.getpid()}\n".encode())
                assert _json("--pod", "demo")["running"] is True
            finally:
                os.close(fd)

    def test_no_pod_for_the_directory_exits_1(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        with _seed(tmp_path):
            monkeypatch.chdir(tmp_path)
            assert runner.invoke(_app, ["status"]).exit_code == 1


class TestModelProfiles:
    def test_every_member_row_names_its_models_profile(self, tmp_path: Path) -> None:
        from docket.teams import fleet as _fleet

        with _seed(tmp_path):
            _fleet.meta_set("demo-implementer", "model", "local/qwen")

            body = _json("--pod", "demo")

            profiles = {m["role"]: m["modelProfile"] for m in body["members"]}
            assert profiles == {"lead": "hosted", "implementer": "local"}

    def test_the_text_names_one_profile_when_every_member_shares_it(self, tmp_path: Path) -> None:
        with _seed(tmp_path):
            out = runner.invoke(_app, ["status", "--pod", "demo"]).output

            assert _field(out, "models") == "hosted"

    def test_the_text_names_each_role_when_they_differ(self, tmp_path: Path) -> None:
        from docket.teams import fleet as _fleet

        with _seed(tmp_path):
            _fleet.meta_set("demo-implementer", "model", "local/qwen")

            out = runner.invoke(_app, ["status", "--pod", "demo"]).output

            line = _field(out, "models")
            assert "lead hosted" in line and "implementer local" in line


class TestTheFieldBlock:
    """`status` prints one aligned block of lowercase fields, in the words `text` gives."""

    def _out(self) -> str:
        return runner.invoke(_app, ["status", "--pod", "demo"]).output

    def test_a_pod_with_one_done_and_one_failed_task_reads_in_short_words(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from docket.tasks.application import runs as _runs

        with _seed(tmp_path):
            _tasks("demo", "done", "failed")
            _trace("demo", "a", "done")
            _trace("demo", "b", "failed")
            monkeypatch.setattr(
                DocketDriver,
                "usage",
                lambda self, agent_id: UsageReport(
                    totals=UsageTotals(input_tokens=4_600, output_tokens=158)
                ),
            )
            run = _runs.create_run("cli", "demo")
            _runs.finish_run(run["id"], state="failed", error="boom")

            out = self._out()
            lines = [ln for ln in out.splitlines() if ln.strip()]

            assert lines[0] == "docket - pod demo"
            assert [ln.split()[0] for ln in lines[1:11]] == [
                "path",
                "status",
                "members",
                "models",
                "tasks",
                "tokens",
                "finished",
                "last",
                "sandbox",
                "service",
            ]
            assert _field(out, "tasks") == "1 failed"
            assert _field(out, "tokens") == "9.2k in · 316 out"
            assert _field(out, "finished").startswith("1 done · 1 failed · mean ")
            last = _field(out, "last run").split()
            assert last[0] == run["id"][:17] and last[1] == "failed"
            assert _field(out, "service") == "off · docket start"
            assert "pending" not in out and "K " not in out and run["id"] not in out

    def test_no_queued_task_reads_none_queued(self, tmp_path: Path) -> None:
        with _seed(tmp_path):
            assert _field(self._out(), "tasks") == "none queued"

    def test_only_the_non_zero_counts_are_named(self, tmp_path: Path) -> None:
        with _seed(tmp_path):
            _tasks("demo", "pending", "running", "waiting_input")

            assert _field(self._out(), "tasks") == "1 pending · 1 running · 1 waiting input"

    def test_a_running_service_names_its_port(self, tmp_path: Path) -> None:
        import fcntl
        import os

        with _seed(tmp_path) as home:
            fd = os.open(home / "state" / "serve.pid", os.O_RDWR | os.O_CREAT, 0o600)
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                os.write(fd, f"{os.getpid()}\n7399\n".encode())
                assert _field(self._out(), "service") == "running on :7399"
            finally:
                os.close(fd)

    def test_the_fleet_table_has_five_columns_and_the_same_task_words(self, tmp_path: Path) -> None:
        with _seed(tmp_path):
            _tasks("demo", "failed")

            out = runner.invoke(_app, ["status", "--all"]).output
            header = next(ln for ln in out.splitlines() if ln.startswith("POD"))
            row = next(ln for ln in out.splitlines() if ln.startswith("demo "))

            assert header.split() == ["POD", "STATUS", "MEMBERS", "TASKS", "PATH"]
            assert "1 failed" in row and "pending" not in row

    def test_history_columns_use_the_lowercase_k(self, tmp_path: Path) -> None:
        from docket.agent import session as _sess
        from docket.agent.ports import TokenUsage, user

        with _seed(tmp_path):
            _sess.append_messages(
                "agent:demo-lead:default",
                [user("hi")],
                usage=TokenUsage(input_tokens=20_200, output_tokens=767),
                now="2026-11-02T12:00:00Z",
            )

            out = runner.invoke(_app, ["status", "--pod", "demo", "--history"]).output

            row = next(ln for ln in out.splitlines() if ln.startswith("2026-11-02"))
            assert row.split() == ["2026-11-02", "1", "20.2k", "767"]


class TestRolesJsonIsNothing:
    def test_a_pod_with_a_roles_file_is_told_nothing(self, tmp_path: Path) -> None:
        with _seed(tmp_path):
            stray = current_home().pod_config_dir("demo") / "roles.json"
            stray.parent.mkdir(parents=True, exist_ok=True)
            stray.write_text("{}")

            body = _json("--pod", "demo")
            out = runner.invoke(_app, ["status", "--pod", "demo"]).output

            assert "needsUpdate" not in body
            assert "needs update" not in out


class TestPaused:
    def test_a_budget_paused_pod_says_so_in_json_and_text(self, tmp_path: Path) -> None:
        from docket.teams import fleet as _fleet

        with _seed(tmp_path):
            _fleet.meta_set("demo-lead", "paused", True)
            _fleet.meta_set("demo-lead", "pausedReason", "budget")

            body = _json("--pod", "demo")
            out = runner.invoke(_app, ["status", "--pod", "demo"]).output

            assert body["paused"] is True and body["pausedReason"] == "budget"
            line = _field(out, "paused")
            assert "budget" in line and "docket run --resume" in line

    def test_a_pod_that_is_not_paused_has_no_paused_row(self, tmp_path: Path) -> None:
        with _seed(tmp_path):
            body = _json("--pod", "demo")
            out = runner.invoke(_app, ["status", "--pod", "demo"]).output

            assert body["paused"] is False and body["pausedReason"] == ""
            assert "paused" not in out

    def test_all_json_carries_it_per_pod(self, tmp_path: Path) -> None:
        from docket.teams import fleet as _fleet

        with _seed(tmp_path):
            _fleet.meta_set("demo-lead", "paused", True)
            _fleet.meta_set("demo-lead", "pausedReason", "budget")

            assert _json("--all")["projects"][0]["paused"] is True


class TestQueueCounts:
    def test_the_task_block_is_the_pod_reports_queue_counts_plus_approved_ready(
        self, tmp_path: Path
    ) -> None:
        from docket.hops.application import report as _pod_report

        with _seed(tmp_path):
            _tasks("demo", "pending", "pending", "running", "waiting_approval", "failed", "done")

            tasks = _json("--pod", "demo")["tasks"]

            assert tasks == {**_pod_report.task_counts("demo"), "approvedReady": 0}
            assert tasks["done"] == 1 and tasks["pending"] == 2 and "completed" not in tasks


class TestAllPods:
    def test_all_shows_failed_counts(self, tmp_path: Path) -> None:
        with _seed(tmp_path):
            _tasks("demo", "failed", "failed")
            assert "2 failed" in runner.invoke(_app, ["status", "--all"]).output

    def test_all_json_carries_the_inventory(self, tmp_path: Path) -> None:
        with _seed(tmp_path):
            body = _json("--all")
            assert [p["id"] for p in body["projects"]] == ["demo"]
            assert {"timestamp", "channels", "agents"} <= set(body)
            assert {a["id"] for a in body["agents"]} == {"demo-lead", "demo-implementer"}


class TestHistory:
    def test_history_with_no_dated_data_is_an_empty_list(self, tmp_path: Path) -> None:
        with _seed(tmp_path):
            assert _json("--pod", "demo", "--history", "--days", "2") == {"history": []}


class TestHistoryByDay:
    def test_history_prints_one_row_per_utc_day(self, tmp_path: Path) -> None:
        from docket.agent import session as _sess
        from docket.agent.ports import TokenUsage, user

        with _seed(tmp_path):
            for member, day, tokens in (
                ("demo-lead", "2026-11-02", 100),
                ("demo-implementer", "2026-11-02", 50),
                ("demo-lead", "2026-11-03", 30),
            ):
                _sess.append_messages(
                    f"agent:{member}:default",
                    [user("hi")],
                    usage=TokenUsage(input_tokens=tokens, output_tokens=1),
                    now=f"{day}T12:00:00Z",
                )

            body = _json("--pod", "demo", "--history")
            text = runner.invoke(_app, ["status", "--pod", "demo", "--history"]).output

            assert body == {
                "history": [
                    {"date": "2026-11-02", "turns": 2, "input": 150, "output": 2},
                    {"date": "2026-11-03", "turns": 1, "input": 30, "output": 1},
                ]
            }
            assert "2026-11-02" in text and "2026-11-03" in text
            assert "No dated session data yet" not in text


class TestHistoryTrend:
    def test_plain_mode_prints_no_trend_row_for_several_days(self, tmp_path: Path) -> None:
        from docket.agent import session as _sess
        from docket.agent.ports import TokenUsage, user

        with _seed(tmp_path):
            for day, tokens in (("2026-11-02", 100), ("2026-11-03", 300)):
                _sess.append_messages(
                    "agent:demo-lead:default",
                    [user("hi")],
                    usage=TokenUsage(input_tokens=tokens, output_tokens=1),
                    now=f"{day}T12:00:00Z",
                )

            out = runner.invoke(_app, ["status", "--pod", "demo", "--history"]).output

            assert "trend" not in out
            assert "2026-11-03" in out


class TestUsageSnapshot:
    def test_lists_every_agent_with_its_measured_tokens_and_no_dollar(self, tmp_path: Path) -> None:
        with _seed(tmp_path):
            snap = _status.usage_snapshot()
            assert {a["id"] for a in snap["agents"]} == {"demo-lead", "demo-implementer"}
            assert all({"input", "output", "turns"} <= set(a) for a in snap["agents"])
            assert _dollar_keys(snap) == set()


class TestParkedQuestionAndSandbox:
    def test_a_waiting_input_task_is_counted_and_the_pod_is_waiting(self, tmp_path: Path) -> None:
        """A parked question shows in the JSON count, the pod state and the human Tasks line."""
        with _seed(tmp_path):
            _tasks("demo", "waiting_input", "pending")

            body = _json("--pod", "demo")
            out = runner.invoke(_app, ["status", "--pod", "demo"]).output

            assert body["tasks"]["waitingInput"] == 1
            assert body["status"] == "waiting"
            assert "1 waiting input" in out

    def test_isolation_reports_the_sandbox_state_in_json_and_on_the_line(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """JSON carries the phrase built from sandbox_state; the text has the sandbox field."""
        with _seed(tmp_path):
            monkeypatch.setattr(
                _status,
                "sandbox_state",
                lambda: {"isolation": "off (default)", "network": "open", "backend": "landlock"},
            )
            phrase = "off (default); landlock found, network open"

            assert _json("--pod", "demo")["isolation"] == phrase
            out = runner.invoke(_app, ["status", "--pod", "demo"]).output
            assert _field(out, "sandbox") == "off"

            monkeypatch.setattr(
                _status,
                "sandbox_state",
                lambda: {"isolation": "on", "network": "none", "backend": "docker"},
            )
            assert _json("--pod", "demo")["isolation"] == "on (docker, network none)"

    def test_isolation_off_says_the_network_is_not_enforced(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        bind_launcher: Callable[..., Launcher],
    ) -> None:
        """A fresh home has isolation off, so `network none` would read as a cut it is not."""
        with _seed(tmp_path):
            bind_launcher(landlock=True)

            phrase = _json("--pod", "demo")["isolation"]

            assert phrase.endswith("network none (not enforced: isolation off)")


class TestCommandsRows:
    """`status` names the commands the operator allowed and any the repository since changed."""

    def _reviewed(self, tmp_path: Path, run: str) -> Path:
        from docket.governance import review as _rr
        from docket.governance.review import RunItem

        code = tmp_path / "code"
        (code / ".docket").mkdir(parents=True)
        (code / ".docket" / "pipeline.yaml").write_text(
            f"name: p\nsteps:\n  - migrate:\n      run: {run}\n"
        )
        _rr.remember(code, "demo", (RunItem("pipeline-step", "migrate", "make migrate"),))
        return code

    def test_allowed_and_changed_rows(self, tmp_path: Path) -> None:
        from docket.teams import fleet as _fleet
        from docket.teams import pod as _pod_core

        with _seed(tmp_path):
            code = self._reviewed(tmp_path, "make evil")
            _fleet.meta_set(_pod_core.member_id("demo", "lead"), "codebase", str(code))
            result = runner.invoke(_app, ["status", "--pod", "demo"])
            assert result.exit_code == 0
            assert "  commands " in result.output
            assert "1 allowed on " in result.output and "(code " in result.output
            assert "1 changed in the repository, waiting for your OK: docket run asks" in (
                result.output
            )

    def test_no_review_no_rows(self, tmp_path: Path) -> None:
        with _seed(tmp_path):
            result = runner.invoke(_app, ["status", "--pod", "demo"])
            assert not any(ln.startswith("  commands ") for ln in result.output.splitlines())

    def test_unchanged_has_no_changed_row(self, tmp_path: Path) -> None:
        from docket.teams import fleet as _fleet
        from docket.teams import pod as _pod_core

        with _seed(tmp_path):
            code = self._reviewed(tmp_path, "make migrate")
            _fleet.meta_set(_pod_core.member_id("demo", "lead"), "codebase", str(code))
            result = runner.invoke(_app, ["status", "--pod", "demo"])
            assert (
                "1 allowed on " in result.output
                and "changed in the repository" not in result.output
            )
