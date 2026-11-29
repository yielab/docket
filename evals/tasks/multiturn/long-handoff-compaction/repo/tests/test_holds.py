import unittest

from holds import hold_minutes


class HoldTests(unittest.TestCase):
    def test_a_hold_has_a_length(self) -> None:
        self.assertGreater(hold_minutes(0), 0)

    def test_an_extension_lengthens_it(self) -> None:
        self.assertGreater(hold_minutes(1), hold_minutes(0))

    def test_the_length_is_whole_minutes(self) -> None:
        self.assertIsInstance(hold_minutes(2), int)


if __name__ == "__main__":
    unittest.main()
