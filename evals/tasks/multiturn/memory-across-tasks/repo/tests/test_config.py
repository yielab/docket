import unittest

import config


class ConfigTests(unittest.TestCase):
    def test_the_endpoint_names_the_region(self) -> None:
        self.assertTrue(config.endpoint("mail").endswith(f".{config.REGION}.notifier.example"))

    def test_retries_are_kept(self) -> None:
        self.assertEqual(config.RETRIES, 3)


if __name__ == "__main__":
    unittest.main()
