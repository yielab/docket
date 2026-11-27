"""`docket log` -- the count argument, the unknown-verb refusal and the chain check."""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path

import pytest
from typer.testing import CliRunner

from docket.governance.audit import audit_log
from docket.interfaces.cli.app import app
from docket.kernel.home import Home, use_home

SUBJECT = "docket.interfaces.cli.commands.log"

runner = CliRunner()


@pytest.fixture
def home(tmp_path: Path) -> Iterator[Path]:
    with use_home(Home(tmp_path / "home")):
        yield tmp_path / "home"


def _record(count: int) -> None:
    for i in range(count):
        audit_log("keys.add", f"entry-{i}")


class TestLog:
    def test_a_leading_number_limits_the_entries(self, home: Path) -> None:
        _record(5)
        result = runner.invoke(app, ["log", "2"])
        assert result.exit_code == 0
        assert "entry-4" in result.output and "entry-3" in result.output
        assert "entry-2" not in result.output

    def test_json_prints_the_raw_lines(self, home: Path) -> None:
        _record(2)
        result = runner.invoke(app, ["log", "--json"])
        assert result.exit_code == 0
        assert [json.loads(line)["detail"] for line in result.output.splitlines()] == [
            "entry-0",
            "entry-1",
        ]

    def test_json_on_an_empty_log_prints_nothing(self, home: Path) -> None:
        result = runner.invoke(app, ["log", "--json"])
        assert result.exit_code == 0
        assert result.output == ""

    def test_an_unknown_verb_is_a_usage_error(self, home: Path) -> None:
        assert runner.invoke(app, ["log", "bogus"]).exit_code == 2

    def test_a_word_that_is_not_a_count_is_named_with_the_usage(self, home: Path) -> None:
        result = runner.invoke(app, ["log", "abc"])
        assert result.exit_code == 2
        assert "'abc'" in result.output and "[N]" in result.output
        assert "No such command" not in result.output

    def test_summary_and_json_cannot_be_combined(self, home: Path) -> None:
        result = runner.invoke(app, ["log", "--summary", "--json"])
        assert result.exit_code == 2
        assert "cannot be combined" in result.stderr

    def test_the_empty_log_message_names_what_is_recorded_without_scope(self, home: Path) -> None:
        result = runner.invoke(app, ["log"])
        assert result.exit_code == 0
        assert "No log yet." in result.output
        assert "scope" not in result.output


class TestTable:
    def test_the_header_names_the_count_and_the_columns_are_when_who_what_detail(
        self, home: Path
    ) -> None:
        _record(2)
        lines = runner.invoke(app, ["log"]).output.splitlines()
        assert "docket - log last 20 changes" in lines
        assert next(ln for ln in lines if ln.startswith("WHEN")).split() == [
            "WHEN",
            "WHO",
            "WHAT",
            "DETAIL",
        ]

    def test_one_change_is_singular(self, home: Path) -> None:
        _record(1)
        assert "last 1 change" in runner.invoke(app, ["log", "1"]).output

    def test_the_time_is_a_clock_not_an_iso_stamp(self, home: Path) -> None:
        _record(1)
        out = runner.invoke(app, ["log"]).output
        assert "T" not in next(ln for ln in out.splitlines() if "keys.add" in ln).split()[0]
        assert "Z " not in out

    def test_a_long_detail_is_printed_whole_and_a_whole_task_id_is_cut_short(
        self, home: Path
    ) -> None:
        task = "task-72c18ef7-3d2d-445e-9607-77b03da61274"
        detail = f"project=demo task={task} " + "roles:lead:a->b," * 20 + "[bold]kept[/bold]"
        audit_log("task.enqueue", detail)
        out = runner.invoke(app, ["log"]).output
        assert detail.replace(task, task[:18]) in out
        assert task not in out

    def test_the_footer_names_the_file(self, home: Path) -> None:
        _record(1)
        out = runner.invoke(app, ["log"]).output
        assert "docket log --json" in out and "audit.log" in out


class TestSummary:
    def test_the_figures_are_two_fields_and_the_definition_is_one_note(self, home: Path) -> None:
        out = runner.invoke(app, ["log", "--summary"]).output
        lines = out.splitlines()
        assert "docket - log summary" in lines
        assert any(ln.startswith("  tokens per finished task") for ln in lines)
        assert any(ln.startswith("  cache hits") for ln in lines)
        assert [ln for ln in lines if ln.startswith("- Counted tokens")]
        assert "counted" not in out.replace("Counted tokens", "")


class TestVerify:
    def test_a_clean_chain_exits_zero(self, home: Path) -> None:
        _record(3)
        assert runner.invoke(app, ["log", "verify"]).exit_code == 0

    def test_a_tampered_line_exits_one(self, home: Path) -> None:
        _record(3)
        logf = Home(home).audit_log
        lines = logf.read_text(encoding="utf-8").splitlines()
        first = json.loads(lines[0])
        first["detail"] = "forged"
        lines[0] = json.dumps(first)
        logf.write_text("\n".join(lines) + "\n", encoding="utf-8")
        assert runner.invoke(app, ["log", "verify"]).exit_code == 1
