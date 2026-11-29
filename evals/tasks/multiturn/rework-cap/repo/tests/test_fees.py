import unittest

from fees import late_fee


class LateFeeTests(unittest.TestCase):
    def test_a_round_balance(self) -> None:
        self.assertEqual(late_fee(10_000), 150)

    def test_a_small_round_balance(self) -> None:
        self.assertEqual(late_fee(2_000), 30)

    def test_nothing_owed_costs_nothing(self) -> None:
        self.assertEqual(late_fee(0), 0)


if __name__ == "__main__":
    unittest.main()
