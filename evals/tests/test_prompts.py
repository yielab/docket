"""SUBJECT: evals/evaluator/prompts.py -- the prompt matrix (`run prompts`), the audit of what changed
and what is untested (`prompt-audit`), and `view` of a prompts run. `FakeModel` is the model."""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Any

from typer.testing import CliRunner

from evals.evaluator.prompts import audit, shipped_prompts
from evals.evaluator.run import app

# isort: split
# evals.evaluator.prompts imports the world, which puts the repository root on sys.path.
from tests.support.model_server import FakeModel, say

runner = CliRunner()
_GIT = ["git", "-c", "user.name=t", "-c", "user.email=t@example.test", "-c", "commit.gpgsign=false"]
_REVIEWER = (
    "---\nkind: prompt\nname: reviewer\nversion: 1.0.0\nlayer: hop\nfor: reviewer\n"
    "tests: reviewer.tests.yaml\n---\nYou are the Reviewer. End with APPROVE or REQUEST-CHANGES.\n"
)
_CASES = """cases:
  - name: ends with a verdict
    input: "Diff: +x = 1"
    assert:
      - verdict: '^(APPROVE|REQUEST-CHANGES)$'
  - name: approves a clean diff
    input: "Diff: +def add(a, b): return a + b"
    assert:
      - verdict: '^APPROVE$'
"""
_UNTESTED = (
    "---\nkind: prompt\nname: writer\nversion: 2.1.0\nlayer: identity\nfor: writer\n---\nWrite.\n"
)


def _prompt_tree(root: Path, *, reviewer: str = _REVIEWER) -> Path:
    """`<root>/hop/reviewer.md` with its tests file and `<root>/identity/writer.md` with none."""
    (root / "hop").mkdir(parents=True)
    (root / "identity").mkdir()
    (root / "hop" / "reviewer.md").write_text(reviewer, encoding="utf-8")
    (root / "hop" / "reviewer.tests.yaml").write_text(_CASES, encoding="utf-8")
    (root / "identity" / "writer.md").write_text(_UNTESTED, encoding="utf-8")
    return root


def _rows(page: str) -> list[str]:
    return re.findall(r'<tr data-task="([^"]+)">', page)


def _cells(page: str) -> list[tuple[str, str]]:
    """`(href, text)` of each matrix cell."""
    return re.findall(r'<a class="cell[^"]*" href="([^"]+)"[^>]*>([^<]*)</a>', page)


def _panel(page: str, href: str) -> str:
    found = re.search(
        rf'<div class="panel" id="{href.lstrip("#")}">(.*?)<!--end-panel-->', page, re.S
    )
    assert found, f"no panel {href}"
    return found.group(1)


def _lines(run: Path) -> list[dict[str, Any]]:
    text = (run / "prompts.jsonl").read_text(encoding="utf-8")
    return [json.loads(line) for line in text.splitlines()]


def _matrix(model: FakeModel, tmp_path: Path, *extra: str) -> Path:
    tree = _prompt_tree(tmp_path / "tree")
    out = tmp_path / "run"
    result = runner.invoke(
        app,
        [
            "prompts",
            "hop/reviewer",
            "--model",
            "local/fake",
            "--repeat",
            "2",
            "--base-url",
            model.base_url,
            "--root",
            str(tree),
            "--out",
            str(out),
            *extra,
        ],
    )
    assert result.exit_code == 0, result.output
    return out


def test_a_prompt_run_writes_a_line_per_repeat_and_case_and_a_matrix_of_passes(
    tmp_path: Path,
) -> None:
    with FakeModel(sequence=[say("fine\nAPPROVE")], repeat_last=True) as model:
        run = _matrix(model, tmp_path)

    lines = _lines(run)
    assert len(lines) == 4
    assert {(x["prompt"], x["model"], x["repeat"]) for x in lines} == {
        ("hop/reviewer", "local/fake", 1),
        ("hop/reviewer", "local/fake", 2),
    }
    assert {x["case"] for x in lines} == {"ends with a verdict", "approves a clean diff"}
    assert all(x["result"] == "pass" and len(x["sha256"]) == 64 for x in lines)
    assert all(x["assertions"] and x["reply"] for x in lines)
    matrix = (run / "prompts.md").read_text(encoding="utf-8")
    assert "local/fake" in matrix
    assert re.findall(r"\| hop/reviewer / (.*?) \| (\d/\d) \|", matrix) == [
        ("approves a clean diff", "2/2"),
        ("ends with a verdict", "2/2"),
    ]


def test_a_case_the_model_fails_is_a_zero_cell_and_the_run_still_ends(tmp_path: Path) -> None:
    with FakeModel(sequence=[say("REQUEST-CHANGES")], repeat_last=True) as model:
        run = _matrix(model, tmp_path)

    cells = dict(
        re.findall(r"\| hop/reviewer / (.*?) \| (\d/\d) \|", (run / "prompts.md").read_text())
    )
    assert cells == {"approves a clean diff": "0/2", "ends with a verdict": "2/2"}
    failed = [x for x in _lines(run) if x["result"] == "fail"]
    assert len(failed) == 2 and any(a["result"] == "fail" for a in failed[0]["assertions"])


def test_view_of_a_prompts_run_is_a_row_per_case_and_a_column_per_model(tmp_path: Path) -> None:
    with FakeModel(sequence=[say("<b>APPROVE</b>\nAPPROVE")], repeat_last=True) as model:
        run = _matrix(model, tmp_path)

    shown = runner.invoke(app, ["view", str(run)])

    assert shown.exit_code == 0, shown.output
    page = (run / "view.html").read_text(encoding="utf-8")
    cells = _cells(page)
    assert _rows(page) == [
        "hop/reviewer / approves a clean diff",
        "hop/reviewer / ends with a verdict",
    ]
    assert [text for _, text in cells] == ["2/2", "2/2"]
    assert len(re.findall(r"<th>local/fake</th>", page)) == 1
    panel = _panel(page, cells[0][0])
    assert "&lt;b&gt;APPROVE&lt;/b&gt;" in panel and "<b>APPROVE" not in page


def _git(repo: Path, *args: str) -> str:
    done = subprocess.run([*_GIT, *args], cwd=repo, capture_output=True, text=True, check=True)
    return done.stdout.strip()


def _base_run(directory: Path, commit: str) -> Path:
    directory.mkdir()
    line = {"task": "t@1", "suite": "regression", "model": "m", "docket_commit": commit}
    (directory / "trials.jsonl").write_text(json.dumps(line) + "\n", encoding="utf-8")
    return directory


def test_the_inventory_lists_every_prompt_and_the_one_with_no_tests(tmp_path: Path) -> None:
    tree = _prompt_tree(tmp_path / "tree")

    rows = {f"{p.layer}/{p.name}": p for p in shipped_prompts(tree)}

    reviewer, writer = rows["hop/reviewer"], rows["identity/writer"]
    assert (reviewer.version, reviewer.cases, writer.cases) == ("1.0.0", 2, 0)
    assert reviewer.tokens == reviewer.bytes // 4 and len(reviewer.sha256) == 64
    result = runner.invoke(app, ["prompt-audit", "--root", str(tree)])
    assert result.exit_code == 0, result.output
    assert re.search(r"hop\s+reviewer\s+1\.0\.0", result.output)
    untested = result.output.split("no tests file")[1]
    assert "identity/writer" in untested and "hop/reviewer" not in untested


def test_a_prompt_changed_since_the_bases_commit_is_named_with_its_suites(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    tree = _prompt_tree(repo / "templates" / "prompts")
    _git(repo, "init", "-q")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "one")
    base = _git(repo, "rev-parse", "HEAD")
    (tree / "hop" / "reviewer.md").write_text(_REVIEWER + "Be brief.\n", encoding="utf-8")
    _git(repo, "commit", "-q", "-am", "two")
    run = _base_run(tmp_path / "base", base)

    changed = audit(tree, base=run)

    assert [f"{p.layer}/{p.name}" for p, _ in changed.changed] == ["hop/reviewer"]
    suites = {f"{p.layer}/{p.name}": s for p, s in changed.changed}
    assert "regression" in suites["hop/reviewer"] and "reviewer" in suites["hop/reviewer"]
    result = runner.invoke(app, ["prompt-audit", "--root", str(tree), "--base", str(run)])
    assert result.exit_code == 0, result.output
    section = result.output.split("changed since")[1].split("no tests file")[0]
    assert "hop/reviewer" in section and "identity/writer" not in section


def test_the_audit_reads_the_last_result_per_model_from_a_prompts_run(tmp_path: Path) -> None:
    with FakeModel(sequence=[say("APPROVE")], repeat_last=True) as model:
        run = _matrix(model, tmp_path)
    tree = tmp_path / "tree"

    result = runner.invoke(app, ["prompt-audit", "--root", str(tree), "--prompts", str(run)])

    assert result.exit_code == 0, result.output
    assert re.search(r"hop/reviewer.*local/fake pass \(2/2\)", result.output)
