import unittest

import checkout


class CheckoutTests(unittest.TestCase):
    def test_regular_invoice_total(self) -> None:
        self.assertEqual(checkout.invoice_total(10_000, 500), 10_500)

    def test_half_up_rounding_edge(self) -> None:
        self.assertEqual(checkout.invoice_total(500, 1_250), 563)

    def test_receipt_preserves_order_id(self) -> None:
        self.assertEqual(checkout.receipt_metadata("order-17")["order_id"], "order-17")

    def test_an_even_split(self) -> None:
        self.assertEqual(checkout.split_evenly(90, 3), [30, 30, 30])
        self.assertEqual(sum(checkout.split_evenly(101, 4)), 101)


if __name__ == "__main__":
    unittest.main()
