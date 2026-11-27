"""``docket pod check`` reaches the verdict the live gate reaches, for every tool kind."""

from __future__ import annotations

from pathlib import Path
from typing import NoReturn

import pytest
from tests.support.cli import invoke_pod
from tests.support.pods import build_pod
from tests.support.pods import seed_empty_home as _seed

from docket.agent.tools import registry as _tools
from docket.governance import gate as _gate
from docket.hops.application import builtin_tools as _builtin_tools
from docket.teams import pod

SUBJECT = "docket.interfaces.cli.commands.pod_config"


def _notify(*_a: object) -> NoReturn:
    raise AssertionError("a dry run never executes a tool")


def _with_send_tool(monkeypatch: pytest.MonkeyPatch) -> None:
    """The built-in registry plus one tool that acts outside the machine (none ships built in)."""
    real = _builtin_tools.builtin_registry

    def registry(project: str = "") -> _tools.ToolRegistry:
        out = real(project)
        out.register(
            _tools.Tool(
                name="notify",
                description="",
                parameters={"type": "object", "required": ["url"]},
                handler=_notify,
                kind="send",
            )
        )
        return out

    monkeypatch.setattr(_builtin_tools, "builtin_registry", registry)


def _oracle(tool: str, args: dict[str, str]) -> tuple[str, str]:
    """What ``evaluate_tool_call`` says for the registered *tool* called with *args*."""
    found = _builtin_tools.builtin_registry("proj").get(tool)
    assert found is not None
    verdict = _gate.evaluate_tool_call(
        found, args, _tools.ToolContext(role="implementer", project="proj")
    )
    return verdict.decision, verdict.reason


def _shown(output: str) -> tuple[str, str]:
    """The ``result`` and ``reason`` rows a ``pod check`` printed, whitespace-normalised."""
    flat = " ".join(output.split())
    result = flat.split(" result ", 1)[1].split(" ", 1)[0]
    reason = flat.split(" reason ", 1)[1] if " reason " in flat else ""
    return result, reason.split(" policy ", 1)[0]


def _check(tool: str, text: str) -> str:
    result = invoke_pod(["check", text, "--role", "implementer", "--tool", tool, "--pod", "proj"])
    assert result.exit_code == 0, result.output
    return str(result.output)


class TestPodCheckIsTheLiveGate:
    def test_a_tool_that_acts_outside_the_machine_asks(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        with _seed(tmp_path):
            build_pod("proj", pod.DEFAULT_POD_ROLES, codebase="/src/proj")
            _with_send_tool(monkeypatch)
            decision, reason = _oracle("notify", {"url": "https://example.com/hook"})
            assert decision == "ask"
            assert _shown(_check("notify", "https://example.com/hook")) == (decision, reason)

    def test_a_non_exec_tool_whose_argument_is_high_risk_asks(self, tmp_path: Path) -> None:
        with _seed(tmp_path):
            build_pod("proj", pod.DEFAULT_POD_ROLES, codebase="/src/proj")
            decision, reason = _oracle("process_stop", {"pgid": "stripe refund"})
            assert decision == "ask"
            assert "high-risk" in reason
            assert _shown(_check("process_stop", "stripe refund")) == (decision, reason)

    def test_an_exec_tool_is_judged_as_before(self, tmp_path: Path) -> None:
        with _seed(tmp_path):
            build_pod("proj", pod.DEFAULT_POD_ROLES, codebase="/src/proj")
            expected = _oracle("bash", {"command": "git push origin production"})
            assert expected[0] != "allow"
            assert _shown(_check("bash", "git push origin production")) == expected

    def test_a_read_tool_still_allows(self, tmp_path: Path) -> None:
        with _seed(tmp_path):
            build_pod("proj", pod.DEFAULT_POD_ROLES, codebase="/src/proj")
            assert _oracle("read", {"path": "README.md"}) == ("allow", "")
            assert _shown(_check("read", "README.md")) == ("allow", "")


class TestPodCheckWithoutARole:
    def test_a_command_is_checked_as_the_first_member_that_holds_bash(self, tmp_path: Path) -> None:
        with _seed(tmp_path):
            build_pod("proj", pod.DEFAULT_POD_ROLES, codebase="/src/proj")
            result = invoke_pod(["check", "git push --force origin main", "--pod", "proj"])
            assert result.exit_code == 0, result.output
            assert _shown(str(result.output))[0] == "ask"
            assert "checked as implementer" in result.output

    def test_role_still_wins(self, tmp_path: Path) -> None:
        with _seed(tmp_path):
            build_pod("proj", pod.DEFAULT_POD_ROLES, codebase="/src/proj")
            result = invoke_pod(
                ["check", "git status", "--role", "reviewer", "--pod", "proj"],
            )
            assert result.exit_code == 0, result.output
            assert "checked as" not in result.output
            assert " ".join(result.output.split()).count(" role reviewer ") == 1

    def test_a_pod_where_no_member_holds_bash_names_its_roles(self, tmp_path: Path) -> None:
        with _seed(tmp_path):
            build_pod("proj", ("lead",), codebase="/src/proj")
            assert invoke_pod(["set", "deniedTools", "bash", "--pod", "proj"]).exit_code == 0
            result = invoke_pod(["check", "ls", "--pod", "proj"])
            assert result.exit_code == 2
            assert "lead" in result.output
