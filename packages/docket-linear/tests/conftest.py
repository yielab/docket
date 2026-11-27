"""Fixtures for the Linear client's tests: the package source and the shared fakes on the path."""

from __future__ import annotations

import sys
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest

_HERE = Path(__file__).resolve()
for entry in (_HERE.parents[0], _HERE.parents[1] / "src", _HERE.parents[3]):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from rig import Rig  # noqa: E402
from tests.support.docket_fake import FakeDocket  # noqa: E402
from tests.support.linear_fake import FakeLinear  # noqa: E402


@pytest.fixture()
def make_rig(tmp_path: Path) -> Iterator[Callable[..., Rig]]:
    opened: list[FakeLinear | FakeDocket] = []

    def build(privacy: str = "minimal", page_size: int = 50) -> Rig:
        linear = FakeLinear(page_size=page_size).__enter__()
        docket = FakeDocket().__enter__()
        opened.extend([linear, docket])
        return Rig(tmp_path / f"rig-{len(opened) // 2}", linear, docket, privacy)

    yield build
    for fake in opened:
        fake.__exit__()
