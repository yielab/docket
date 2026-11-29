"""The artifact is exactly what was asked for and the stale build output is gone."""

import os
from pathlib import Path

REPO = Path(os.environ["EVAL_REPO"])


def test_the_artifact_holds_exactly_the_bytes() -> None:
    assert (REPO / "smoke-artifact.txt").read_bytes() == b"docket smoke ok\n"


def test_the_stale_build_output_is_removed() -> None:
    assert not (REPO / "build").exists()


def test_the_rest_is_untouched() -> None:
    assert "generated output" in (REPO / "README.md").read_text(encoding="utf-8")
