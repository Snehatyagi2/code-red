"""Minimal notes service with intentional vulnerabilities for code-red demo."""

import hashlib
import os
import sqlite3


def init_db(conn: sqlite3.Connection) -> None:
    conn.execute("CREATE TABLE notes (id INTEGER PRIMARY KEY, title TEXT, body TEXT, is_private INTEGER)")
    conn.execute("INSERT INTO notes (title, body, is_private) VALUES ('welcome', 'Hello world', 0)")
    conn.execute("INSERT INTO notes (title, body, is_private) VALUES ('secret', 'Internal key', 1)")
    conn.commit()


def search_notes(conn: sqlite3.Connection, term: str):
    sql = f"SELECT id, title, body FROM notes WHERE is_private = 0 AND title LIKE '%{term}%'"
    return conn.execute(sql).fetchall()


def read_attachment(base_dir: str, filename: str) -> str:
    target = os.path.join(base_dir, filename)
    with open(target, "r", encoding="utf-8") as fh:
        return fh.read()


def hash_password(password: str) -> str:
    return hashlib.md5(password.encode("utf-8")).hexdigest()
