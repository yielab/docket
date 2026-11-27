"""``docket pod validate`` and ``docket pod plan`` on a pipeline file, through the pod group."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tests.support import home as _support_home
from tests.support.cli import invoke_pod
from tests.support.pods import write_meta as _write_meta

from docket.hops.application import steps as _steps
from docket.teams import pod as _teams_pod

_hermetic = _support_home.hermetic_trace_on

SUBJECT = "docket.interfaces.cli.commands.pod"

_VALID_PIPELINE = """\
kind: pipeline
name: sample
description: A sample pipeline.
steps:
  - plan: lead
  - build: implementer
    verify: null
"""

_TIMED_PIPELINE = """\
kind: pipeline
name: timed
steps:
  - build: implementer
    timeout: 1200
    verify: null
  - review: reviewer
"""

_INVALID_PIPELINE = """\
kind: pipeline
name: broken
steps:
  - build: implementer
    verifyCommand: "pytest -q"
"""


def _run(*args: str) -> Any:
    return invoke_pod(list(args))


def _plan(*args: str) -> Any:
    return _run("plan", "--pod", "demo", *args)


class TestPipelineValidateCli:
    def test_missing_file_is_an_error(self, tmp_path: Path) -> None:
        assert _run("validate", str(tmp_path / "nope.yaml")).exit_code == 1

    def test_valid_file_returns_zero(self, tmp_path: Path) -> None:
        f = tmp_path / "sample.pipeline.yaml"
        f.write_text(_VALID_PIPELINE)
        assert _run("validate", str(f)).exit_code == 0

    def test_invalid_file_returns_one(self, tmp_path: Path) -> None:
        f = tmp_path / "broken.pipeline.yaml"
        f.write_text(_INVALID_PIPELINE)
        assert _run("validate", str(f)).exit_code == 1

    def test_unresolvable_step_model_provider_returns_one_naming_the_step(
        self, tmp_path: Path
    ) -> None:
        f = tmp_path / "bad-model.pipeline.yaml"
        f.write_text(_VALID_PIPELINE.replace("    verify:", "    model: nope/x\n    verify:"))
        result = _run("validate", str(f))
        assert result.exit_code == 1
        assert "build" in result.output
        assert "nope" in result.output


class TestPipelinePlanCli:
    def test_unknown_project_is_an_error(self) -> None:
        assert _run("plan", "--pod", "no-such-project").exit_code == 1

    def test_default_pipeline_plan_renders(self) -> None:
        _write_meta("demo-lead")
        result = _plan()
        assert result.exit_code == 0
        assert "default" in result.output
        assert "lead" in result.output
        assert "demo-lead" in result.output

    def test_respond_pod_plan_renders_its_blueprint_pipeline_with_no_skips(self) -> None:
        """Every one of a respond pod's five steps has a present member -- none renders as
        "skipped — role not in pod"."""
        _write_meta("demo-lead", {"blueprint": "respond"})
        for role in ("researcher", "writer", "reviewer", "actor"):
            _write_meta(f"demo-{role}")

        result = _plan()

        assert result.exit_code == 0
        for role in ("researcher", "writer", "reviewer", "actor"):
            assert role in result.output
        assert "skipped — role not in pod" not in result.output

    def test_custom_file_plan_renders_that_pipeline(self, tmp_path: Path) -> None:
        _write_meta("demo-lead")
        f = tmp_path / "sample.pipeline.yaml"
        f.write_text(_VALID_PIPELINE)
        result = _plan("--pipeline", str(f))
        assert result.exit_code == 0
        assert "Pipeline: sample" in result.output
        assert "build" in result.output
        assert "source  file '" in result.output
        assert str(f) in "".join(result.output.split())  # a long path may wrap inside its column

    def test_a_pipeline_file_without_kind_is_planned(self, tmp_path: Path) -> None:
        _write_meta("demo-lead")
        f = tmp_path / "plain.yaml"
        f.write_text(_VALID_PIPELINE.replace("kind: pipeline\n", ""))
        assert _plan("--pipeline", str(f)).exit_code == 0

    def test_plan_renders_a_step_model_override(self, tmp_path: Path) -> None:
        _write_meta("demo-lead")
        _write_meta("demo-implementer")
        f = tmp_path / "with-model.pipeline.yaml"
        f.write_text(_VALID_PIPELINE.replace("    verify:", "    model: strong\n    verify:"))
        result = _plan("--pipeline", str(f))
        assert result.exit_code == 0
        assert "model strong" in result.output

    def test_default_pipeline_plan_names_the_built_in_source(self) -> None:
        _write_meta("demo-lead")
        result = _plan()
        assert result.exit_code == 0
        assert "source  built-in default" in result.output

    def test_blueprint_pipeline_plan_names_the_blueprint_source(self) -> None:
        _write_meta("demo-lead", {"blueprint": "respond"})
        for role in ("researcher", "writer", "reviewer", "actor"):
            _write_meta(f"demo-{role}")
        result = _plan()
        assert result.exit_code == 0
        assert "source  blueprint 'respond'" in result.output

    def test_bound_pipeline_plan_names_the_bound_source(self, tmp_path: Path) -> None:
        from docket.interfaces.cli.commands.pod_settings import _pod_config_set_pipeline

        _write_meta("demo-lead")
        _write_meta("demo-implementer")
        f = tmp_path / "sample.pipeline.yaml"
        f.write_text(_VALID_PIPELINE)
        _pod_config_set_pipeline("demo", "demo-lead", str(f))

        result = _plan()

        assert result.exit_code == 0
        assert "source  bound pipeline (hash " in result.output
        assert "Pipeline: sample" in result.output

    def test_invalid_custom_file_is_an_error(self, tmp_path: Path) -> None:
        _write_meta("demo-lead")
        f = tmp_path / "broken.pipeline.yaml"
        f.write_text(_INVALID_PIPELINE)
        assert _plan("--pipeline", str(f)).exit_code == 1

    def test_plan_shows_each_steps_clock_the_guards_and_the_pod_cap(self, tmp_path: Path) -> None:
        _write_meta("demo-lead", {"turnTimeoutS": 600})
        _write_meta("demo-implementer")
        _write_meta("demo-reviewer")
        f = tmp_path / "timed.pipeline.yaml"
        f.write_text(_TIMED_PIPELINE)

        result = _plan("--pipeline", str(f))
        flat = " ".join(result.output.split())

        assert result.exit_code == 0
        assert "build clock 20m 00s (step)" in flat
        assert "review clock 10m 00s (pod)" in flat
        assert "rounds 200 (default)" in flat
        assert "tool calls 400 (default)" in flat
        assert "token budget none" in flat

    def test_plan_names_the_default_clock_and_the_pod_token_cap(self, tmp_path: Path) -> None:
        _write_meta("demo-lead", {"budgetTokens": 500000})
        _write_meta("demo-implementer")
        _write_meta("demo-reviewer")
        f = tmp_path / "timed.pipeline.yaml"
        f.write_text(_TIMED_PIPELINE)

        result = _plan("--pipeline", str(f))
        flat = " ".join(result.output.split())

        assert "review clock 5m 00s (default)" in flat
        assert "token budget 500k" in flat

    def test_plan_json_carries_the_same_limits(self, tmp_path: Path) -> None:
        _write_meta("demo-lead", {"turnTimeoutS": 600, "budgetTokens": 500000})
        _write_meta("demo-implementer")
        _write_meta("demo-reviewer")
        f = tmp_path / "timed.pipeline.yaml"
        f.write_text(_TIMED_PIPELINE)

        result = _plan("--pipeline", str(f), "--json")

        assert result.exit_code == 0
        assert json.loads(result.stdout) == {
            "pod": "demo",
            "source": f"file '{f}'",
            "pipeline": "timed",
            "steps": [
                {"id": "build", "timeoutS": {"value": 1200, "source": "step"}},
                {"id": "review", "timeoutS": {"value": 600, "source": "pod"}},
            ],
            "guards": {
                "rounds": {"value": 200, "source": "default"},
                "toolCalls": {"value": 400, "source": "default"},
            },
            "budgetTokens": 500000,
        }

    def test_plan_renders_from_the_real_executor_not_a_second_printer(self) -> None:
        """`plan`'s output must come from pipeline.domain.plan.render_plan/resolve_plan -- the
        exact same function the real executor calls."""
        from docket.pipeline.domain import plan as _orch
        from docket.teams import roles as _archetypes

        _write_meta("demo-lead")
        result = _plan()
        assert result.exit_code == 0

        expected_spec = _steps.effective_pipeline("demo", None)
        expected_plan = _orch.resolve_plan(
            expected_spec,
            _teams_pod.pod_full_roster("demo"),
            registry=_archetypes.load_registry(),
        )
        assert _orch.render_plan(expected_plan) in result.output
