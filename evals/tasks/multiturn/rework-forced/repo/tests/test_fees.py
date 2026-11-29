import unittest

from fees import service_fee


class ServiceFeeTests(unittest.TestCase):
    def test_a_round_amount(self) -> None:
        self.assertEqual(service_fee(10_000), 250)

    def test_a_small_round_amount(self) -> None:
        self.assertEqual(service_fee(4_000), 100)

    def test_nothing_costs_nothing(self) -> None:
        self.assertEqual(service_fee(0), 0)


if __name__ == "__main__":
    unittest.main()
