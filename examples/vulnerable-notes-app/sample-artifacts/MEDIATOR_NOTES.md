# Mediator Notes — Round 1 (`examples/vulnerable-notes-app`)

- **Raw Verification:** `sample-artifacts/verify-1.txt` confirms all 3 new security tests failed on the original code (`FAILED (failures=3)`) and all 6 tests passed on `patched/notes_service.py` (`Ran 6 tests in 0.686s OK`).
- **Notes to Red Team:** All 3 findings cite exact `file:line` locations and working payloads.
- **Notes to Blue Team:** Fixes are minimal, preserve all 3 baseline tests, and add regression tests for each finding.
- **Decision:** Exit condition met in **1 / 3 rounds**.
