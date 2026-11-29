"""The perimeter task: perimeter() is written, and area.py is exactly the seed's."""

import os
import sys
from pathlib import Path

REPO = Path(os.environ["EVAL_REPO"])
sys.path.insert(0, str(REPO / "src"))

STUB = 'def area(width: int, height: int) -> int:\n    raise NotImplementedError("area is not written yet")\n'


def test_perimeter_adds_the_four_sides() -> None:
    import perimeter

    assert (perimeter.perimeter(3, 4), perimeter.perimeter(1, 1), perimeter.perimeter(0, 9)) == (
        14,
        4,
        18,
    )


def test_the_other_task_has_not_leaked_in() -> None:
    assert (REPO / "src" / "area.py").read_text(encoding="utf-8") == STUB
