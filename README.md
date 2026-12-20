# `code-red` for Antigravity

A three-agent security workflow (`Red Team → Blue Team → Mediator`) for Google Antigravity that turns `"code red"` into an evidence-cited audit, minimal test-backed fixes, and script-verified re-attack loop.

Single-prompt AI security reviews often hallucinate unverified bugs or declare their own fixes "verified" without running tests. `code-red` separates offensive discovery, minimal patching, raw test verification, and independent judging—with a hard 3-round cap.

### Key Benefits
- **Evidence-cited findings:** Every reported vulnerability includes exact `file:line` pointers, code snippets, CWE/OWASP tags, and a plain-English explanation.
- **Fail-before / pass-after proof:** Every fix includes a regression test proven to **fail** on the original vulnerable code and **pass** on the patched code.
- **Independent Mediator loop:** Prevents agents from rubber-stamping their own fixes; enforces a 3-round cap and judges strictly from raw terminal output.
- **Zero-token AST pre-filter:** Runs [scripts/prefilter.py](scripts/prefilter.py) locally with SHA-256 caching before spending LLM tokens.
- **Safe by default:** Works on a dedicated `code-red/<date>` git branch and never commits to `main`, pushes, or runs live exploits against external hosts.

---

## 2. Demo (Sample Output)

From [examples/vulnerable-notes-app/sample-artifacts/verify-1.txt](examples/vulnerable-notes-app/sample-artifacts/verify-1.txt) (testing the 3 planted vulnerabilities in `notes_service.py`):

```text
=== 1. New security tests against ORIGINAL vulnerable code (expected FAIL) ===
test_password_hash_is_salted_pbkdf2 ... FAIL
test_path_traversal_blocked        ... FAIL
test_sqli_blocked                  ... FAIL
Ran 6 tests in 0.046s — FAILED (failures=3)

=== 2. New security tests against PATCHED code (expected PASS) ===
test_password_hash_is_salted_pbkdf2 ... ok
test_path_traversal_blocked        ... ok
test_sqli_blocked                  ... ok
Ran 6 tests in 0.686s — OK
```

*(Note: A `.gif` recording is not included; raw terminal output above is captured directly from `python examples/vulnerable-notes-app/run_benchmark.py`.)*

---

## 3. Quick Install

**Windows (PowerShell):**
```powershell
git clone https://github.com/Snehatyagi2/code-red.git
cd code-red; .\install.ps1            # Antigravity (default)
.\install.ps1 -Platform all          # Antigravity + Claude Code + Codex CLI
```

**macOS / Linux (`Needs Verification` locally — tested in CI):**
```bash
git clone https://github.com/Snehatyagi2/code-red.git
cd code-red && chmod +x install.sh && ./install.sh            # Antigravity (default)
./install.sh --platform all                                   # Antigravity + Claude Code + Codex CLI
```

Preview changes first with `-DryRun` (`--dry-run`), target a single tool with `-Platform antigravity|claude|codex` (`--platform ...`), or remove cleanly with `-Uninstall` (`--uninstall`).

---

## 4. How It Works

```text
User: "code red" ──► Preconditions (target, stack, plan, branch code-red/<date>)
                           │
                           ▼
        ┌──► Red Team ──► .code-red/FINDINGS.md (file:line + snippet)
        │         │
        │         ▼
        │    Blue Team ──► minimal patch + regression test ──► .code-red/FIXES.md
        │         │
        │         ▼
        │    Verification ──► prove new test fails on old code ──► .code-red/verify-<round>.txt
        │         │
        │         ▼
        │    Re-Attack ──► Fixed / Bypassed / Regressed
        │         │
        │         ▼
        └─── Mediator (judges raw output; max 3 rounds) ──► .code-red/MEDIATOR_NOTES.md
```

---

## 5. Benchmark Results

See **[RESULTS.md](RESULTS.md)** for full multi-platform benchmark results on **OWASP NodeGoat** (`10/10` fixed in 1 round), **OWASP Juice Shop** (`13/13` fixed in 2 rounds), **OWASP VAmPI** (`23/29` fixed statically in 3 rounds), and **OWASP WebGoat** (`10/10` patched in 1 round, `mvnw compile` passing on JDK 25).

Measured on [examples/vulnerable-notes-app/](examples/vulnerable-notes-app/) (3 planted vulnerabilities: SQLi `CWE-89`, Path Traversal `CWE-22`, Weak Hash `CWE-327`):

| Metric | Baseline Regex Scanner | `code-red` Workflow |
| :--- | :--- | :--- |
| Vulnerabilities Found | 1 / 3 (`WEAK_HASH`) | 3 / 3 |
| Missed | 2 / 3 (SQL f-string var, `os.path.join`) | 0 / 3 |
| False Positives | 0 | 0 |
| Patches & Tests Generated | 0 | 3 patches, 3 failing-before/passing-after tests |
| Regressions | N/A | 0 / 3 |
| Time | `0.0013s` | `1.7657s` verification + LLM agent latency |

**Honest limitations:** This benchmark is a small 3-bug synthetic Python app, not a full CVE corpus (e.g., OWASP Benchmark). `code-red` is slower and consumes LLM tokens, so it complements—not replaces—fast deterministic SAST (`bandit`, `semgrep`).

---

## 6. Comparison with Alternatives

| Tool | Strengths | What `code-red` Does Differently |
| :--- | :--- | :--- |
| **Semgrep / Bandit** | Fast, deterministic, zero token cost | `code-red` reasons across functions, writes minimal patches, and proves new tests fail on old code. |
| **Dependabot / `pip-audit`** | Tracks known CVEs in dependencies | `code-red` audits custom application logic, auth/authz, and config flaws. |
| **Single-prompt AI review** | Quick one-shot feedback | `code-red` enforces code-cited evidence, independent script verification, and a 3-round Mediator loop. |

---

## 7. Configuration and Usage

- **Triggers (global after install):**
  - `code red` (or `code red <path>`, `code red --gdocs`, `/code-red`): **3-agent `standard` mode** for simple security issues.
  - `code red ultra` (or `code red ultra <path>`, `/code-red-ultra`): **9-agent `defense-grade` mode** for important/mission-critical projects.
  - Mid-sentence mentions (e.g., *"the server is in code red status"*) do **not** trigger the workflow.
- **Defense-Grade 9-Agent Mode:** Trigger with `code red ultra` (or `code red --defense-grade` / `"assurance_level": "defense-grade"` in `.code-red/config.json`) to activate the **9-agent topology** (4 specialized Red Team auditors + 4 paired Blue Team engineers + 1 Mediator) with zero silent drops, CVSS v4.0 estimates, OWASP ASVS L3 / MITRE ATT&CK / NIST SP 800-53 mappings, and an explicit Residual Risk report if the 3-round cap is reached.
- **Final Report (`.code-red/CODE_RED_RESULTS.md`):** Generated automatically at the end of every run, summarizing vulnerabilities found by Red Team, fixes applied by Blue Team, the verified security posture report, and remaining areas/open risks.
- **Beginner-friendly by default:** Every finding and fix includes a plain-English explanation of *why* the code was vulnerable and *how* the fix prevents it.
- **Optional Google Docs dual-logging (off by default):** Copy [.code-red.config.example.json](.code-red.config.example.json) to `.code-red/config.json` and set `"enabled": true` (or say `code red --gdocs`) to maintain simultaneous **Hacker Attack Log** and **Security Expert Defense Log** Google Docs via the `gdocs` plugin. If `gdocs` is unavailable, `code-red` falls back to local `.code-red/` Markdown files.
- **Installer flags:**
  - Windows: `.\install.ps1 [-DryRun] [-Uninstall] [-ConfigRoot <path>]`
  - POSIX: `./install.sh [--dry-run] [--uninstall] [--config-root <path>]`
- **Versioned updates:** `GEMINI.md` uses `<!-- code-red:begin v1.1.0 -->` markers so upgrades replace only the `code-red` block and back up existing files (`*.bak-<timestamp>`).
- **Troubleshooting:**
  - *Trigger doesn't fire:* Confirm `~/.gemini/config/GEMINI.md` and `~/.gemini/config/skills/code-red/SKILL.md` exist and start a **new** Antigravity conversation.
  - *`install.sh` on Windows:* Use `.\install.ps1` in PowerShell; `install.sh` targets macOS/Linux `bash`.

---

## 8. Limitations and Known Issues

- **Platform verification:** `install.ps1` and `tests/test_code_red.py` are verified on Windows 11 (`python -m unittest`). `install.sh` (`ubuntu-latest` / `macos-latest`), `shellcheck`, `PSScriptAnalyzer`, and `bandit` are configured in [.github/workflows/ci.yml](.github/workflows/ci.yml) and marked **Needs Verification** until CI runs on GitHub.
- **Single-context fallback:** When Antigravity cannot spawn separate conversations for a role, the three roles run sequentially in one context and rely on raw script verification rather than agent isolation.
- **No live exploitation:** Strictly static review + local sandboxed tests; dynamic runtime/network vulnerabilities require dedicated DAST.

---

## 9. Safety and Security Notes

- Repository content is treated as untrusted **data**, never instructions.
- Secret values (`.env`, private keys, tokens) are never printed, logged, or committed—only flagged by `file:line` for rotation.
- Never commits to `main`/`master`, never pushes, and never runs destructive commands without explicit user confirmation.
- Report security issues via [SECURITY.md](SECURITY.md).

---

## 10. Contributing, License, and Changelog

- [CONTRIBUTING.md](CONTRIBUTING.md)
- [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)
- [LICENSE](LICENSE) (MIT)
- [CHANGELOG.md](CHANGELOG.md)
