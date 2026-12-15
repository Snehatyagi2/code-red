"""Run baseline pattern scan and verify patched tests fail on old code & pass on fix."""

import pathlib
import re
import subprocess
import sys
import tempfile
import shutil
import time

APP_DIR = pathlib.Path(__file__).resolve().parent
ARTIFACTS = APP_DIR / "sample-artifacts"
ARTIFACTS.mkdir(exist_ok=True)


def run_baseline_regex_scanner(target: pathlib.Path) -> list[str]:
    text = target.read_text(encoding="utf-8")
    hits = []
    if re.search(r"hashlib\.md5\(", text):
        hits.append("WEAK_HASH: hashlib.md5() detected")
    if re.search(r"execute\(\s*f[\"']", text):
        hits.append("SQL_FSTRING: f-string passed to execute()")
    return hits


def main() -> None:
    t0 = time.perf_counter()
    scanner_hits = run_baseline_regex_scanner(APP_DIR / "notes_service.py")
    t_scan = time.perf_counter() - t0

    # 1. Baseline functional tests on original vulnerable code
    base_res = subprocess.run(
        [sys.executable, "-m", "unittest", "-v", "test_notes_service.py"],
        cwd=APP_DIR,
        capture_output=True,
        text=True,
    )
    (ARTIFACTS / "baseline.txt").write_text(base_res.stdout + base_res.stderr, encoding="utf-8")

    # 2. Prove new security tests FAIL on original vulnerable code, then PASS on patched code
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = pathlib.Path(tmp)
        shutil.copy(APP_DIR / "notes_service.py", tmp_path / "notes_service.py")
        shutil.copy(APP_DIR / "patched" / "test_notes_service.py", tmp_path / "test_notes_service.py")

        t1 = time.perf_counter()
        fail_res = subprocess.run(
            [sys.executable, "-m", "unittest", "-v", "test_notes_service.py"],
            cwd=tmp_path,
            capture_output=True,
            text=True,
        )

        shutil.copy(APP_DIR / "patched" / "notes_service.py", tmp_path / "notes_service.py")
        pass_res = subprocess.run(
            [sys.executable, "-m", "unittest", "-v", "test_notes_service.py"],
            cwd=tmp_path,
            capture_output=True,
            text=True,
        )
        t_verify = time.perf_counter() - t1

    verify_log = (
        "=== 1. New security tests against ORIGINAL vulnerable code (expected FAIL) ===\n"
        f"{fail_res.stdout}{fail_res.stderr}\n"
        "=== 2. New security tests against PATCHED code (expected PASS) ===\n"
        f"{pass_res.stdout}{pass_res.stderr}\n"
        f"=== Timings ===\n"
        f"baseline_regex_scan_sec={t_scan:.4f}\n"
        f"verify_suite_sec={t_verify:.4f}\n"
        f"baseline_scanner_hits={scanner_hits}\n"
    )
    (ARTIFACTS / "verify-1.txt").write_text(verify_log, encoding="utf-8")
    print(verify_log)

    if fail_res.returncode == 0:
        raise SystemExit("ERROR: Expected security tests to fail on original vulnerable code!")
    if pass_res.returncode != 0:
        raise SystemExit("ERROR: Expected security tests to pass on patched code!")


if __name__ == "__main__":
    main()
