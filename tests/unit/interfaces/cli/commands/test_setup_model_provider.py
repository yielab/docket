"""`docket setup provider add` says the provider, then the roles it moved, once."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from tests.support.home import home as _home
from typer.testing import CliRunner

from docket.interfaces.cli.app import app
from docket.models.adapters import openai_http as _llm
from docket.models.application import probe as _probe

SUBJECT = "docket.interfaces.cli.commands.setup_model_provider"

_runner = CliRunner()


def _serving(monkeypatch: pytest.MonkeyPatch, *ids: str) -> None:
    monkeypatch.setattr(
        _llm, "probe_models", lambda *a, **k: _probe.ProbeResult(status=200, model_ids=list(ids))
    )


def _pod_member(home: Path) -> None:
    ws = home / "state" / "workspaces" / "projects" / "shop-implementer"
    ws.mkdir(parents=True)
    (ws / ".docket-meta.json").write_text(
        json.dumps(
            {
                "kind": "project",
                "scope": "project",
                "role": "implementer",
                "pod": "shop",
                "model": "local/local-model",
            }
        )
    )


def _lines(output: str) -> list[str]:
    return output.splitlines()


class TestProviderAddSaysTheResult:
    def test_the_first_line_carries_the_url_and_the_model(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        with _home(tmp_path):
            _serving(monkeypatch, "qwen3-30b-a3b")

            result = _runner.invoke(
                app, ["setup", "provider", "add", "custom", "http://127.0.0.1:1/v1"]
            )

            assert result.exit_code == 0, result.output
            first = next(ln for ln in _lines(result.stdout) if "Provider custom" in ln)
            assert first.endswith("http://127.0.0.1:1/v1 - model qwen3-30b-a3b")

    def test_without_moved_roles_the_roles_line_prints_once(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        with _home(tmp_path):
            _serving(monkeypatch, "abc")

            out = _runner.invoke(
                app, ["setup", "provider", "add", "custom", "http://127.0.0.1:1/v1"]
            ).stdout

            assert "Moved" not in out
            assert out.count("lead -> custom/abc") == 1

    def test_moved_roles_print_the_pairs_once_and_one_note(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        with _home(tmp_path) as home:
            _serving(monkeypatch)
            monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
            _pod_member(home)

            result = _runner.invoke(
                app,
                ["setup", "provider", "add", "anthropic", "--credential", "fake-ant-" + "x" * 40],
            )

            assert result.exit_code == 0, result.output
            lines = _lines(result.stdout)
            moved = next(i for i, ln in enumerate(lines) if "Moved 1 agent in 1 pod" in ln)
            assert lines[moved + 1].split() == ["POD", "ROLE", "WAS", "NOW"]
            assert (
                sum("shop implementer local/local-model" in " ".join(ln.split()) for ln in lines)
                == 1
            )
            assert "lead ->" not in result.stdout
            notes = [ln for ln in lines if ln.startswith("- ")]
            assert len(notes) == 1
            assert (
                "keep roles as they were: docket setup provider add anthropic --no-preset"
                in notes[0]
            )

    def test_the_other_served_models_share_that_note(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        with _home(tmp_path) as home:
            _serving(monkeypatch, "/srv/models/big.gguf", "small", "other")
            _pod_member(home)

            out = _runner.invoke(
                app, ["setup", "provider", "add", "custom", "http://127.0.0.1:1/v1"]
            ).stdout

            notes = [ln for ln in _lines(out) if ln.startswith("- ")]
            assert len(notes) == 1
            assert "also served: other, small" in notes[0] and "--no-preset" in notes[0]
            assert " - " in notes[0]

    def test_served_models_without_moved_roles_are_one_note_after_the_roles(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        with _home(tmp_path):
            _serving(monkeypatch, "abc", "small")

            lines = _lines(
                _runner.invoke(
                    app, ["setup", "provider", "add", "custom", "http://127.0.0.1:1/v1"]
                ).stdout
            )

            roles = next(i for i, ln in enumerate(lines) if "lead -> custom/abc" in ln)
            assert lines[roles + 1] == "- also served: small"
