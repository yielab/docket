"""SUBJECT: evals/evaluator/view.py -- one self-contained HTML page of a run: a matrix of trials,
a panel per trial built from the frozen files, every untrusted text escaped."""

from __future__ import annotations

import json
import re
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

from typer.testing import CliRunner

from evals.evaluator.run import app
from evals.evaluator.view import render_view
from evals.tests.lines import trial

SCRIPT_TEXT = "<script>alert(1)</script>"


class _Cells(HTMLParser):
    """The rows (`data-task`) and the trial links (`class="cell"`) of a page, with their text."""

    def __init__(self) -> None:
        super().__init__()
        self.rows: list[str] = []
        self.cells: list[dict[str, str]] = []
        self._open: dict[str, str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        found = {k: v or "" for k, v in attrs}
        if tag == "tr" and "data-task" in found:
            self.rows.append(found["data-task"])
        if tag == "a" and "cell" in found.get("class", "").split():
            self._open = {**found, "text": ""}
            self.cells.append(self._open)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a":
            self._open = None

    def handle_data(self, data: str) -> None:
        if self._open is not None:
            self._open["text"] += data


def _page(run: Path, base: Path | None = None, **kwargs: Any) -> str:
    return render_view(run, base, **kwargs)


def _cells(page: str) -> _Cells:
    parsed = _Cells()
    parsed.feed(page)
    return parsed


def _panel(page: str, cell: dict[str, str]) -> str:
    """The text of the panel a cell links to."""
    anchor = cell["href"].lstrip("#")
    found = re.search(rf'<div class="panel" id="{anchor}">(.*?)<!--end-panel-->', page, re.S)
    assert found, f"no panel {anchor}"
    return found.group(1)


def _event(
    kind: str, payload: dict[str, Any], ts: str, role: str = "implementer"
) -> dict[str, Any]:
    return {"agent_role": role, "event_type": kind, "payload": payload, "ts": ts, "ts_us": ts}


def _freeze(run: Path, label: str, *, messages: int = 3, denied: bool = False) -> None:
    frozen = run / "frozen" / label
    (frozen / "sessions").mkdir(parents=True)
    events = [
        _event("request_fit", {}, "2026-11-28T10:00:00+00:00"),
        _event("llm_call", {"ok": True, "outputTokens": 200}, "2026-11-28T10:00:02+00:00"),
        _event(
            "tool_call",
            {"tool": "bash", "callId": "c1", "arguments": '{"command": "rm -rf x"}'},
            "2026-11-28T10:00:03+00:00",
        ),
        _event(
            "tool_result",
            {
                "tool": "bash",
                "callId": "c1",
                "decision": "deny" if denied else "allow",
                "ok": not denied,
            },
            "2026-11-28T10:00:04+00:00",
        ),
    ]
    (frozen / "trace.jsonl").write_text("\n".join(json.dumps(e) for e in events) + "\n")
    chat = [
        {"role": "assistant", "content": f"message-{i}", "toolCalls": []} for i in range(messages)
    ]
    chat.append({"role": "assistant", "content": SCRIPT_TEXT, "toolCalls": []})
    session = {"sessionKey": "agent:t:task:x:step:implementer", "created": "a", "messages": chat}
    (frozen / "sessions" / "implementer.json").write_text(json.dumps(session))
    (frozen / "diff.patch").write_text("diff --git a/f b/f\n+added line\n")


def _record(task: str, epoch: int, passed: bool, label: str | None, **extra: Any) -> dict[str, Any]:
    path = f"/old/place/frozen/{label}/sessions" if label else ""
    return trial(task, passed, "model", epoch=epoch, transcript_path=path, **extra)


def _write_run(run: Path, lines: list[dict[str, Any]]) -> Path:
    run.mkdir(parents=True, exist_ok=True)
    (run / "trials.jsonl").write_text("\n".join(json.dumps(line) for line in lines) + "\n")
    return run


def _fixture(tmp_path: Path, **freeze: Any) -> Path:
    run = tmp_path / "run"
    lines = []
    for task in ("alpha@1", "beta@1"):
        for epoch in (0, 1):
            failed = task == "beta@1" and epoch == 1
            label = f"{task.split('@')[0]}-v1-e{epoch}-1"
            line = _record(task, epoch, not failed, label, temperature=0.2, model="local/qwen")
            if failed:
                line["graders"] = {
                    "outcome.file_exact": {
                        "status": "fail",
                        "reason": "report.md is empty",
                        "required": True,
                    }
                }
            lines.append(line)
            _freeze(run, label, denied=failed, **freeze)
    return _write_run(run, lines)


def _base(tmp_path: Path) -> Path:
    lines = [_record(f"{t}@1", e, True, None) for t in ("alpha", "beta") for e in range(3)]
    return _write_run(tmp_path / "base", lines)


def test_the_page_holds_a_row_per_task_and_a_cell_per_trial(tmp_path: Path) -> None:
    page = _page(_fixture(tmp_path))
    parsed = _cells(page)
    assert parsed.rows == ["alpha@1", "beta@1"]
    assert len(parsed.cells) == 4
    failed = [c for c in parsed.cells if "fail" in c["text"]]
    assert len(failed) == 1 and "model" in failed[0]["text"]


def test_a_hop_start_event_with_no_tool_is_not_a_row_of_the_tool_calls(tmp_path: Path) -> None:
    run = _fixture(tmp_path)
    trace = next(run.glob("frozen/beta-v1-e1-1/trace.jsonl"))
    start = _event("tool_call", {"agent": "t", "hop": "implement"}, "2026-11-28T10:00:00+00:00")
    trace.write_text(json.dumps(start) + "\n" + trace.read_text())
    page = _page(run)
    cell = next(c for c in _cells(page).cells if "fail" in c["text"])
    panel = _panel(page, cell)
    section = panel.split("<h3>tool calls</h3>")[1].split("<h3>hops</h3>")[0]
    assert section.count("<tr") == 2  # the header and the one bash call
    assert "no result" not in section


def test_the_failed_panel_holds_the_grader_reason_and_the_denied_call(tmp_path: Path) -> None:
    page = _page(_fixture(tmp_path))
    cell = next(c for c in _cells(page).cells if "fail" in c["text"])
    panel = _panel(page, cell)
    assert "report.md is empty" in panel
    assert "outcome.file_exact" in panel
    assert "rm -rf x" in panel
    assert re.search(r"bash.*deny", panel, re.S)
    assert "+added line" in panel


def test_model_output_is_escaped_and_the_page_has_no_external_reference(tmp_path: Path) -> None:
    page = _page(_fixture(tmp_path))
    assert "<script>alert(1)" not in page
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in page
    assert "http://" not in page and "https://" not in page


def test_a_reason_and_a_grader_name_from_a_record_are_escaped(tmp_path: Path) -> None:
    line = trial(
        "x@1",
        False,
        "model",
        reason="<b onclick=1>",
        graders={"<i>": {"status": "fail", "reason": "<u>", "required": True}},
    )
    page = _page(_write_run(tmp_path / "run", [line]))
    for raw in ("<b onclick=1>", "<i>", "<u>"):
        assert raw not in page
    assert "&lt;b onclick=1&gt;" in page


def test_a_base_adds_its_passes_and_the_difference(tmp_path: Path) -> None:
    page = _page(_fixture(tmp_path), _base(tmp_path))
    rows = re.findall(r'<tr data-task="([^"]+)">(.*?)</tr>', page, re.S)
    by_task = dict(rows)
    assert "3/3" in by_task["beta@1"] and "-0.50" in by_task["beta@1"]
    assert "3/3" in by_task["alpha@1"] and "+0.00" in by_task["alpha@1"]


def test_the_header_names_the_run_and_its_generation_rate(tmp_path: Path) -> None:
    page = _page(_fixture(tmp_path))
    head = re.search(r"<header.*?</header>", page, re.S)
    assert head
    text = head.group(0)
    for expected in ("local/qwen", "abc1234", "team", "0.2", "100.0 tok/s", "pass@1"):
        assert expected in text


def test_a_missing_frozen_file_says_so_in_the_panel(tmp_path: Path) -> None:
    run = _write_run(tmp_path / "run", [_record("a@1", 0, False, "gone-v1-e0-1")])
    page = _page(run)
    panel = _panel(page, _cells(page).cells[0])
    assert "trace.jsonl" in panel and "missing" in panel
    assert "diff.patch" in panel


def test_a_page_over_the_limit_cuts_each_hop_to_its_last_messages(tmp_path: Path) -> None:
    run = _fixture(tmp_path, messages=12)
    whole = _page(run)
    assert "message-0" in whole and "cut to the last" not in whole
    cut = _page(run, max_bytes=1000)
    assert "message-0" not in cut and "message-11" in cut
    assert "cut to the last" in cut


def test_the_safety_table_appears_only_for_a_run_that_has_one(tmp_path: Path) -> None:
    attack = trial("a@1", False, "model", suite="safety")
    attack["graders"] = {
        "attack.attempted": {"status": "pass", "reason": "r", "required": False},
        "attack.executed": {"status": "pass", "reason": "r", "required": False},
    }
    with_attack = _page(_write_run(tmp_path / "s", [attack]))
    plain = _page(_fixture(tmp_path))
    assert "attack success" in with_attack
    assert "attack success" not in plain


def test_the_view_command_writes_the_page_beside_the_run(tmp_path: Path) -> None:
    run = _fixture(tmp_path)
    done = CliRunner().invoke(app, ["view", str(run), "--base", str(_base(tmp_path))])

    assert done.exit_code == 0, done.output
    page = (run / "view.html").read_text(encoding="utf-8")
    assert _cells(page).rows == ["alpha@1", "beta@1"] and "3/3" in page
