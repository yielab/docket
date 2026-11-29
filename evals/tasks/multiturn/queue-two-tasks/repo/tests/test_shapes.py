import unittest

import area
import perimeter


class ShapeTests(unittest.TestCase):
    def test_both_helpers_exist(self) -> None:
        self.assertTrue(callable(area.area))
        self.assertTrue(callable(perimeter.perimeter))


if __name__ == "__main__":
    unittest.main()
