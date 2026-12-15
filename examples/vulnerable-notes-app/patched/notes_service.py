"""Hardened notes service (Blue Team remediation output)."""

import hashlib
import hmac
import os
import secrets
import sqlite3


def init_db(conn: sqlite3.Connection) -> None:
    conn.execute("CREATE TABLE notes (id INTEGER PRIMARY KEY, title TEXT, body TEXT, is_private INTEGER)")
    conn.execute("INSERT INTO notes (title, body, is_private) VALUES ('welcome', 'Hello world', 0)")
    conn.execute("INSERT INTO notes (title, body, is_private) VALUES ('secret', 'Internal key', 1)")
    conn.commit()


def search_notes(conn: sqlite3.Connection, term: str):
    escaped = term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    sql = "SELECT id, title, body FROM notes WHERE is_private = 0 AND title LIKE ? ESCAPE '\\'"
    return conn.execute(sql, (f"%{escaped}%",)).fetchall()


def read_attachment(base_dir: str, filename: str) -> str:
    base_real = os.path.realpath(base_dir)
    target_real = os.path.realpath(os.path.join(base_real, filename))
    if os.path.commonpath([base_real, target_real]) != base_real or target_real == base_real:
        raise ValueError("Invalid attachment path")
    with open(target_real, "r", encoding="utf-8") as fh:
        return fh.read()


def hash_password(password: str, salt: bytes | None = None) -> str:
    salt_bytes = salt if salt is not None else secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt_bytes, 200_000)
    return f"pbkdf2_sha256$200000${salt_bytes.hex()}${dk.hex()}"


def verify_password(password: str, stored: str) -> bool:
    _, iters_s, salt_hex, dk_hex = stored.split("$", 3)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), int(iters_s))
    return hmac.compare_digest(dk.hex(), dk_hex)
