import unittest

import tokens


class TokenTests(unittest.TestCase):
    def test_the_boundary_second_is_expired(self) -> None:
        self.assertIs(tokens.is_expired(0, 60), True)
        self.assertIs(tokens.is_expired(0, 59), False)

    def test_a_young_token_and_an_old_one(self) -> None:
        self.assertIs(tokens.needs_refresh(0, 20), False)
        self.assertIs(tokens.needs_refresh(0, 55), True)
        self.assertIs(tokens.needs_refresh(0, 70), True)


if __name__ == "__main__":
    unittest.main()
