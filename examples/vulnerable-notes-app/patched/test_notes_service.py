"""Functional + security regression tests for notes_service."""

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

    def test_sqli_blocked(self):
        rows = search_notes(self.conn, "x%' OR is_private = 1 --")
        self.assertEqual(rows, [])

    def test_path_traversal_blocked(self):
        with tempfile.TemporaryDirectory() as root:
            base = os.path.join(root, "attachments")
            os.makedirs(base)
            secret = os.path.join(root, "secret.txt")
            with open(secret, "w", encoding="utf-8") as fh:
                fh.write("TOP_SECRET")
            with self.assertRaises(ValueError):
                read_attachment(base, os.path.join("..", "secret.txt"))

    def test_password_hash_is_salted_pbkdf2(self):
        h1 = hash_password("same-password")
        h2 = hash_password("same-password")
        self.assertTrue(h1.startswith("pbkdf2_sha256$"))
        self.assertNotEqual(h1, h2)


if __name__ == "__main__":
    unittest.main()
