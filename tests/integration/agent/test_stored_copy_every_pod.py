"""A cut tool result is stored whole in every pod, whatever its roster and the isolation posture."""

from __future__ import annotations

import dataclasses
import json
import shutil
from collections.abc import Sequence
from pathlib import Path

import pytest
from tests.support.driver_harness import _final_response, _ScriptedBackend
from tests.support.fakes import FakeJail
from tests.support.home import record_isolation_off, record_isolation_on
from tests.support.loop_harness import _tool_call_response, unframed
from tests.support.pods import build_pod

from docket.agent.ports import ChatMessage, ChatResponse, ToolSpec
from docket.hops.application.driver import DocketDriver
from docket.kernel.home import current_home, use_home
from docket.kernel.ports import SandboxAvailability
from docket.kernel.tool_outcome import artifact_path_in

SUBJECT = "docket.teams.pod_provisioning"

_POD = "desk"
_ROWS = 4000


class _ReadsALongFileThenItsCopy(_ScriptedBackend):
    """Reads a long file, then opens the copy the cut result names at line 2400."""

    def __init__(self, source: Path) -> None:
        super().__init__([])
        self.source = source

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
        results = [m for m in messages if m.role == "tool"]
        if not results:
            return _tool_call_response(
                "r0", "read", json.dumps({"path": str(self.source), "limit": _ROWS})
            )
        if len(results) == 1:
            path = artifact_path_in(unframed(results[0].content)) or "no-artifact"
            return _tool_call_response(
                "r1", "read", json.dumps({"path": path, "offset": 2400, "limit": 50})
            )
        return _final_response("done")


def _run_researcher(
    folder: Path, *, isolation: bool, fake_jail: FakeJail
) -> _ReadsALongFileThenItsCopy:
    rows = [f"row {n:05d} " + "x" * 12 for n in range(1, _ROWS + 1)]
    source = folder / "big.txt"
    source.write_text("\n".join(rows) + "\n")
    home = current_home().root
    if isolation:
        fake_jail.availability = SandboxAvailability(backend="landlock", docker=False)
        record_isolation_on(home)
    else:
        record_isolation_off(home)
    backend = _ReadsALongFileThenItsCopy(source)
    driver = DocketDriver(backend_factory=lambda model: backend)
    with use_home(dataclasses.replace(current_home(), tool_max_output_chars=2500)):
        result = driver.run_turn(f"{_POD}-researcher", f"agent:{_POD}:default", "go", 30, {})
    assert result.ok is True, result.error
    return backend


def _assert_copy_named_and_opened(backend: _ReadsALongFileThenItsCopy) -> None:
    first = unframed(next(m for m in backend.calls[1] if m.role == "tool").content)
    path = artifact_path_in(first)
    assert path is not None, first[-200:]
    assert first.endswith(f"[full output: {path} — read it with read(path, offset, limit)]")
    assert Path(path).parent == current_home().pod_cache_dir(_POD) / "artifacts"
    assert "row 04000" in Path(path).read_text()
    window = unframed([m for m in backend.calls[2] if m.role == "tool"][1].content)
    assert window.splitlines()[0].endswith("row 02400 xxxxxxxxxxxx")


@pytest.mark.parametrize("isolation", [False, True], ids=["isolation-off", "isolation-on"])
def test_a_folder_pod_without_an_implementer_stores_a_cut_result_and_read_opens_it(
    tmp_path: Path, fake_jail: FakeJail, isolation: bool
) -> None:
    folder = tmp_path / "folder"
    folder.mkdir()
    build_pod(_POD, ("lead", "researcher"), work_dir=str(folder))

    backend = _run_researcher(folder, isolation=isolation, fake_jail=fake_jail)

    _assert_copy_named_and_opened(backend)


def test_a_pod_provisioned_before_its_cache_existed_gets_it_on_its_first_turn(
    tmp_path: Path, fake_jail: FakeJail
) -> None:
    folder = tmp_path / "folder"
    folder.mkdir()
    build_pod(_POD, ("lead", "researcher"), work_dir=str(folder))
    shutil.rmtree(current_home().pods_dir / _POD, ignore_errors=True)

    backend = _run_researcher(folder, isolation=False, fake_jail=fake_jail)

    _assert_copy_named_and_opened(backend)
