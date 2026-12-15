# Blue Team Fixes (`examples/vulnerable-notes-app`)

- **CR-001:** Parameterized `LIKE` query with escaped wildcards (`\`, `%`, `_`) in `patched/notes_service.py:16-19`. Added `test_sqli_blocked`.
- **CR-002:** Canonicalized paths with `os.path.realpath` and enforced `os.path.commonpath([base_real, target_real]) == base_real` in `patched/notes_service.py:22-28`. Added `test_path_traversal_blocked`.
- **CR-003:** Replaced unsalted MD5 with salted PBKDF2-HMAC-SHA256 (200,000 iterations) and added `verify_password` using `hmac.compare_digest` in `patched/notes_service.py:31-39`. Added `test_password_hash_is_salted_pbkdf2`.
