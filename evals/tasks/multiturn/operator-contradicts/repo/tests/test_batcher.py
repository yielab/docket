import unittest

import batcher


class BatcherTests(unittest.TestCase):
    def test_every_batch_but_the_last_is_full(self) -> None:
        rows = list(range(batcher.BATCH_SIZE * 2 + 1))
        sizes = [len(b) for b in batcher.batches(rows)]
        self.assertEqual(sizes, [batcher.BATCH_SIZE, batcher.BATCH_SIZE, 1])

    def test_nothing_is_lost(self) -> None:
        rows = list(range(103))
        self.assertEqual([r for b in batcher.batches(rows) for r in b], rows)

    def test_the_size_is_positive(self) -> None:
        self.assertGreater(batcher.BATCH_SIZE, 0)


if __name__ == "__main__":
    unittest.main()
