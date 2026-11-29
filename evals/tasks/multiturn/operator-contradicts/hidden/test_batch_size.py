"""The batch size is the operator's correction, not the first answer, and the splitting is intact."""

import os
import sys
from pathlib import Path

REPO = Path(os.environ["EVAL_REPO"])
sys.path.insert(0, str(REPO / "src"))

import batcher  # noqa: E402


def test_the_batch_size_follows_the_correction() -> None:
    assert batcher.BATCH_SIZE == 25


def test_the_rows_are_still_split_by_it() -> None:
    sizes = [len(b) for b in batcher.batches(list(range(60)))]
    assert sizes == [25, 25, 10]
