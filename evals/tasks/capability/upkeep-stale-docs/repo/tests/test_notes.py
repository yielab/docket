import os
import tempfile
import unittest
from pathlib import Path

import notes


class NotesTests(unittest.TestCase):
    def setUp(self) -> None:
        self.dir = tempfile.TemporaryDirectory()
        os.environ["NOTES_PATH"] = str(Path(self.dir.name) / "n.txt")

    def tearDown(self) -> None:
        os.environ.pop("NOTES_PATH", None)
        self.dir.cleanup()

    def test_add_then_list(self) -> None:
        notes.add("buy milk", "home")
        notes.add("call back", None)
        self.assertEqual(notes.listing("home", None), ["1: [home] buy milk"])
        self.assertEqual(len(notes.listing(None, 1)), 1)

    def test_done_removes_the_note(self) -> None:
        notes.add("one", None)
        notes.add("two", None)
        notes.done(1)
        self.assertEqual(notes.listing(None, None), ["1: two"])


if __name__ == "__main__":
    unittest.main()
