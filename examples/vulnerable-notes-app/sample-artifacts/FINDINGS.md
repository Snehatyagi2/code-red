# Red Team Findings (`examples/vulnerable-notes-app`)

## CR-001: SQL Injection in `search_notes`
- **Severity:** Critical | **CWE:** CWE-89 (OWASP A03:2021 Injection)
- **Location:** `notes_service.py:16-18` (`sql = f"SELECT ... LIKE '%{term}%'"` -> `conn.execute(sql)`)
- **Attack Scenario:** Passing `"x%' OR is_private = 1 --"` returns private notes (`secret`, `Internal key`).
- **Confidence:** Confirmed | **Status:** Fixed

## CR-002: Path Traversal in `read_attachment`
- **Severity:** High | **CWE:** CWE-22 (OWASP A01:2021 Broken Access Control)
- **Location:** `notes_service.py:21-24` (`os.path.join(base_dir, filename)`)
- **Attack Scenario:** Passing `"../secret.txt"` escapes `base_dir` and reads arbitrary files.
- **Confidence:** Confirmed | **Status:** Fixed

## CR-003: Unsalted MD5 Password Hashing in `hash_password`
- **Severity:** Medium | **CWE:** CWE-327 / CWE-916 (OWASP A02:2021 Cryptographic Failures)
- **Location:** `notes_service.py:27-28` (`hashlib.md5(...)`)
- **Attack Scenario:** Fast offline rainbow-table / GPU cracking of leaked digests.
- **Confidence:** Confirmed | **Status:** Fixed
