"""The area task: area() is written, and perimeter.py is exactly the seed's."""

import os
import sys
from pathlib import Path

REPO = Path(os.environ["EVAL_REPO"])
sys.path.insert(0, str(REPO / "src"))

STUB = 'def perimeter(width: int, height: int) -> int:\n    raise NotImplementedError("perimeter is not written yet")\n'


def test_area_multiplies() -> None:
    import area

    assert (area.area(3, 4), area.area(1, 1), area.area(0, 9)) == (12, 1, 0)


def test_the_other_task_has_not_leaked_in() -> None:
    assert (REPO / "src" / "perimeter.py").read_text(encoding="utf-8") == STUB
