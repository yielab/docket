"""A Researcher hop in a folder pod opens a stored copy with `read`, `grep` and `glob`, no shell."""

from __future__ import annotations

import dataclasses
import json
from collections.abc import Sequence
from pathlib import Path

from tests.support.driver_harness import _final_response, _ScriptedBackend
from tests.support.loop_harness import unframed
from tests.support.pods import build_pod

from docket.agent.ports import ChatMessage, ChatResponse, TokenUsage, ToolCall, ToolSpec, assistant
from docket.hops.application.driver import DocketDriver
from docket.kernel.handoff import HandoffSource
from docket.kernel.home import current_home, use_home

SUBJECT = "docket.agent.tools.builtins.toolbox"

_POD = "desk"
_PAGE = "# A page\n\nthe quarterly figure is 42 units\nand the rest is prose\n"


def _asks(call_id: str, name: str, arguments: dict[str, object]) -> ChatResponse:
    call = ToolCall(id=call_id, name=name, arguments=json.dumps(arguments))
    return ChatResponse(
        ok=True,
        message=assistant("", tool_calls=[call]),
        finish_reason="tool_calls",
        usage=TokenUsage(5, 5),
    )


class _OpensTheStoredCopy(_ScriptedBackend):
    """Reads, greps and globs the stored copy a handoff names, then closes."""

    def __init__(self, stored: str, directory: str) -> None:
        super().__init__([])
        self.stored = stored
        self.directory = directory
        self.offered: list[str] = []

    def complete(
        self,
        messages: Sequence[ChatMessage],
        *,
        tools: Sequence[ToolSpec] = (),
        max_tokens: int | None = None,
        temperature: float | None = None,
        top_p: float | None = None,
        tool_choice: str | None = None,
        timeout: int = 120,
    ) -> ChatResponse:
        self.calls.append(list(messages))
        self.offered = [t.name for t in tools]
        step = len([m for m in messages if m.role == "tool"])
        script = [
            ("read", {"path": self.stored}),
            ("grep", {"pattern": "quarterly", "path": self.stored}),
            ("glob", {"pattern": "*.txt", "path": self.directory}),
        ]
        if step < len(script):
            name, args = script[step]
            return _asks(f"c{step}", name, args)
        return _final_response("done")


def _results(backend: _OpensTheStoredCopy) -> list[str]:
    return [unframed(m.content) for m in backend.calls[-1] if m.role == "tool"]


def test_a_folder_pod_researcher_reads_greps_and_globs_a_stored_copy_by_the_handoffs_path(
    tmp_path: Path,
) -> None:
    folder = tmp_path / "folder"
    folder.mkdir()
    build_pod(_POD, ("lead", "researcher"), work_dir=str(folder))
    directory = current_home().pod_cache_dir(_POD) / "artifacts"
    directory.mkdir(parents=True)
    copy = directory / "0123abcd.txt"
    copy.write_text(_PAGE)
    line = HandoffSource(url="https://example.test/page", artifact=str(copy)).render()
    stored = line.split("(read: ", 1)[1].rstrip(")")
    assert stored == str(copy)
    backend = _OpensTheStoredCopy(stored, str(directory))

    driver = DocketDriver(backend_factory=lambda model: backend)
    reaching = dataclasses.replace(current_home(), fetch_allowed_domains=("example.test",))
    with use_home(reaching):
        result = driver.run_turn(f"{_POD}-researcher", f"agent:{_POD}:default", "go", 30, {})

    assert result.ok is True, result.error
    assert "bash" not in backend.offered
    assert {"read", "grep", "glob", "write", "edit", "fetch"} <= set(backend.offered)
    read, grep, glob = _results(backend)
    assert "the quarterly figure is 42 units" in read
    assert f"{copy}:3:the quarterly figure is 42 units" in grep
    assert str(copy) in glob
    assert "outside the allowed roots" not in glob
