"""Every pod gets its cache directory at provisioning; a failed attempt removes only what it made."""

from __future__ import annotations

import json
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest
from tests.support.pods import build_pod

from docket.kernel.home import Home, current_home, use_home
from docket.teams import member_workspace as _member_workspace
from docket.teams import pod_provisioning as _pp

SUBJECT = "docket.teams.pod_provisioning"


@contextmanager
def _seed(tmp_path: Path) -> Iterator[Path]:
    home = tmp_path / ".docket"
    (home / "state" / "workspaces" / "projects").mkdir(parents=True)
    (home / "state" / "fleet.json").write_text(json.dumps({"agents": [], "bindings": []}))
    with use_home(Home(home)):
        yield home


class TestPodCache:
    def test_a_pod_without_an_implementer_gets_its_cache_0700_and_no_scratch(
        self, tmp_path: Path
    ) -> None:
        with _seed(tmp_path) as home:
            folder = tmp_path / "folder"
            folder.mkdir()
            build_pod("desk", ("lead", "researcher"), work_dir=str(folder))

            pods = home / "state" / "workspaces" / "pods"
            assert (pods / "desk" / "cache").is_dir()
            for directory in (pods, pods / "desk", pods / "desk" / "cache"):
                assert directory.stat().st_mode & 0o777 == 0o700
            assert not (pods / "desk" / ".scratch").exists()
            assert not current_home().port_alloc_file.exists()

    def test_a_failed_provision_of_a_pod_without_an_implementer_leaves_no_pod_directory(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        calls = {"n": 0}
        real_write = _member_workspace.write_member_workspace

        def flaky_write(*args: object, **kwargs: object) -> None:
            calls["n"] += 1
            if calls["n"] == 2:
                raise OSError("disk full (induced failure)")
            return real_write(*args, **kwargs)  # type: ignore[arg-type]

        with _seed(tmp_path) as home:
            monkeypatch.setattr(_member_workspace, "write_member_workspace", flaky_write)
            folder = tmp_path / "folder"
            folder.mkdir()

            with pytest.raises(_pp.PodProvisionError):
                _pp.provision_members("desk", ("lead", "researcher"), work_dir=str(folder))

            assert calls["n"] == 2
            assert not (home / "state" / "workspaces" / "pods" / "desk").exists()

    def test_a_failed_provision_keeps_a_cache_that_was_there_before(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:

        def failing_write(*args: object, **kwargs: object) -> None:
            raise OSError("disk full (induced failure)")

        with _seed(tmp_path) as home:
            marker = home / "state" / "workspaces" / "pods" / "desk" / "cache" / "keep.txt"
            marker.parent.mkdir(parents=True)
            marker.write_text("kept")
            monkeypatch.setattr(_member_workspace, "write_member_workspace", failing_write)

            with pytest.raises(_pp.PodProvisionError):
                _pp.provision_members("desk", ("lead", "researcher"), work_dir=str(tmp_path))

            assert marker.read_text() == "kept"
