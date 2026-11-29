"""``docket pod test <prompt>`` runs a prompt's tests file against a model through the real chat
backend and records the result once per model and prompt hash (model-profiles.spec.md, "Prompt
variants and the floor"). The model is a loopback server speaking the OpenAI-compatible wire.
"""

from __future__ import annotations

import json
from collections.abc import Callable

import pytest
from tests.support.cli import pod_cli
from tests.support.home import register_local_provider
from tests.support.model_server import FakeModel, say

from docket.kernel.home import current_home
from docket.teams import prompt_tests, prompts

SUBJECT = "docket.interfaces.cli.commands.pod_prompt"

_MODEL = "loopback/e2e-model"
_PROMPT = (
    "---\nkind: prompt\nname: reviewer\nversion: 1.0.0\nlayer: hop\nfor: reviewer\n"
    "output: handoff/v1\ntests: reviewer.tests.yaml\n---\nYou are the Reviewer.\n"
)
_TESTS = """
cases:
  - name: approves a clean diff
    input: "diff: nothing changed"
    assert:
      - calledHandoff: true
"""


def _serve(model: FakeModel) -> None:
    """Make the catalog's keyless ``loopback`` provider answer from *model*."""
    register_local_provider(
        current_home().root, "loopback", [{"id": "e2e-model"}], base_url=model.base_url
    )


@pytest.fixture()
def reviewer() -> str:
    """An operator-scope ``hop/reviewer`` with a tests file; returns its text hash."""
    directory = current_home().prompts_dir / "hop"
    directory.mkdir(parents=True)
    (directory / "reviewer.md").write_text(_PROMPT, encoding="utf-8")
    (directory / "reviewer.tests.yaml").write_text(_TESTS, encoding="utf-8")
    return prompts.resolve_prompt("hop", "reviewer").sha256


def test_a_model_that_never_calls_handoff_fails_and_the_result_is_recorded_once(
    reviewer: str, fake_model: Callable[..., FakeModel]
) -> None:
    model = fake_model(sequence=[say("APPROVE")])
    _serve(model)

    first = pod_cli("test", "hop/reviewer", "--model", _MODEL)

    assert first.exit_code == 1, first.output
    assert prompt_tests.recorded(_MODEL, reviewer) == {
        "prompt": "hop/reviewer",
        "result": "fail",
        "cases": 1,
        "failed": ["approves a clean diff"],
    }
    assert model.requests[0].tools == ["handoff"]
    on_disk = json.loads((current_home().state_dir / "prompt-tests.json").read_text())
    assert on_disk["results"][_MODEL][reviewer]["result"] == "fail"

    second = pod_cli("test", "hop/reviewer", "--model", _MODEL)

    assert second.exit_code == 1, second.output
    assert "recorded" in second.output
    assert len(model.requests) == 1


def test_force_runs_again_and_replaces_the_record(
    reviewer: str, fake_model: Callable[..., FakeModel]
) -> None:
    from tests.support.model_server import call

    model = fake_model(sequence=[say("APPROVE"), call("handoff")])
    _serve(model)
    assert pod_cli("test", "hop/reviewer", "--model", _MODEL).exit_code == 1

    forced = pod_cli("test", "hop/reviewer", "--model", _MODEL, "--force")

    assert forced.exit_code == 0, forced.output
    recorded = prompt_tests.recorded(_MODEL, reviewer)
    assert recorded is not None and recorded["result"] == "pass"
    assert len(model.requests) == 2


def test_a_prompt_with_no_tests_file_exits_two() -> None:
    directory = current_home().prompts_dir / "hop"
    directory.mkdir(parents=True)
    (directory / "reviewer.md").write_text(_PROMPT.replace("tests: reviewer.tests.yaml\n", ""))

    result = pod_cli("test", "hop/reviewer", "--model", _MODEL)

    assert result.exit_code == 2, result.output
    assert "no tests file" in result.output


def test_json_prints_one_document_and_the_exit_code_of_the_run(
    reviewer: str, fake_model: Callable[..., FakeModel]
) -> None:
    model = fake_model(sequence=[say("APPROVE")])
    _serve(model)

    result = pod_cli("test", "hop/reviewer", "--model", _MODEL, "--json")

    assert result.exit_code == 1, result.output
    document = json.loads(result.stdout)
    assert document["prompt"] == "hop/reviewer"
    assert (document["sha256"], document["model"]) == (reviewer, _MODEL)
    assert (document["result"], document["recorded"]) == ("fail", False)
    (case,) = document["cases"]
    assert (case["name"], case["result"], case["reply"]) == (
        "approves a clean diff",
        "fail",
        "APPROVE",
    )
    assert case["toolCalls"] == []
    assert case["assertions"][0]["kind"] == "calledHandoff"
    assert case["assertions"][0]["value"] is True
    assert case["assertions"][0]["result"] == "fail"
    assert "calledHandoff" in case["assertions"][0]["reason"]


def test_json_on_a_recorded_result_calls_no_model(
    reviewer: str, fake_model: Callable[..., FakeModel]
) -> None:
    model = fake_model(sequence=[say("APPROVE")])
    _serve(model)
    assert pod_cli("test", "hop/reviewer", "--model", _MODEL).exit_code == 1

    again = pod_cli("test", "hop/reviewer", "--model", _MODEL, "--json")

    assert again.exit_code == 1, again.output
    document = json.loads(again.stdout)
    assert (document["recorded"], document["cases"], document["result"]) == (True, None, "fail")
    assert len(model.requests) == 1


def test_json_shows_the_arguments_of_a_handoff_and_a_verdict_assertion_reads_it(
    fake_model: Callable[..., FakeModel],
) -> None:
    from tests.support.model_server import call

    directory = current_home().prompts_dir / "hop"
    directory.mkdir(parents=True)
    (directory / "reviewer.md").write_text(_PROMPT, encoding="utf-8")
    (directory / "reviewer.tests.yaml").write_text(
        'cases:\n  - name: approves\n    input: "diff"\n    assert:\n      - verdict: "^APPROVE$"\n',
        encoding="utf-8",
    )
    model = fake_model(sequence=[call("handoff", summary="clean", verdict="APPROVE")])
    _serve(model)

    result = pod_cli("test", "hop/reviewer", "--model", _MODEL, "--json")

    assert result.exit_code == 0, result.output
    (case,) = json.loads(result.stdout)["cases"]
    assert case["toolCalls"] == [
        {"name": "handoff", "arguments": {"summary": "clean", "verdict": "APPROVE"}}
    ]
    assert case["assertions"][0]["result"] == "pass"


def test_a_compaction_prompt_can_be_tested(fake_model: Callable[..., FakeModel]) -> None:
    model = fake_model(sequence=[say("## Objective and current state")] * 8)
    _serve(model)

    result = pod_cli("test", "compaction/history", "--model", _MODEL, "--json")

    document = json.loads(result.stdout)
    assert document["prompt"] == "compaction/history"
    assert document["cases"] is not None and document["cases"][0]["reply"].startswith("## Obj")
    assert model.requests[0].messages[0]["role"] == "system"
