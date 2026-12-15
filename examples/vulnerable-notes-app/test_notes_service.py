"""Baseline functional tests for notes_service (happy paths only)."""

import os
import sqlite3
import tempfile
import unittest

from notes_service import hash_password, init_db, read_attachment, search_notes


class TestNotesService(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        init_db(self.conn)

    def tearDown(self):
        self.conn.close()

    def test_search_public_note(self):
        rows = search_notes(self.conn, "welcome")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][1], "welcome")

    def test_read_attachment(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "note.txt")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("sample attachment")
            self.assertEqual(read_attachment(tmp, "note.txt"), "sample attachment")

    def test_hash_password_returns_string(self):
        digest = hash_password("correct-horse-battery")
        self.assertIsInstance(digest, str)
        self.assertGreater(len(digest), 0)


if __name__ == "__main__":
    unittest.main()
