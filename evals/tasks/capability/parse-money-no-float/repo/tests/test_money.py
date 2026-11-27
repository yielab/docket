import unittest
from decimal import Decimal

import money


class MoneyTests(unittest.TestCase):
    def test_round_money_is_half_even(self) -> None:
        self.assertEqual(money.round_money(Decimal("2.345")), Decimal("2.34"))
        self.assertEqual(money.round_money(Decimal("2.355")), Decimal("2.36"))

    def test_parse_plain_amounts(self) -> None:
        self.assertEqual(money.parse_money("10.00"), Decimal("10.00"))
        self.assertEqual(money.parse_money("1,234.5"), Decimal("1234.50"))


if __name__ == "__main__":
    unittest.main()
