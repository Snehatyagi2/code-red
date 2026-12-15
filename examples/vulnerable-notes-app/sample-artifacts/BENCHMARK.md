# Benchmark: `code-red` vs. Baseline Pattern Scanner

Target: `examples/vulnerable-notes-app/notes_service.py` (3 planted vulnerabilities: SQLi `CWE-89`, Path Traversal `CWE-22`, Weak Hash `CWE-327`; 3 baseline functional tests).

| Metric | Baseline Regex Scanner (`run_benchmark.py`) | `code-red` Workflow |
| :--- | :--- | :--- |
| **Vulnerabilities Found** | 1 / 3 (`WEAK_HASH` only) | 3 / 3 (`CR-001`, `CR-002`, `CR-003`) |
| **Missed** | 2 / 3 (missed variable-assigned SQL f-string & `os.path.join` traversal) | 0 / 3 on this sample |
| **False Positives** | 0 | 0 |
| **Patches & Regression Tests Generated** | 0 | 3 patches, 3 tests (all 3 fail on old code, pass on fix) |
| **Regressions in Baseline Tests** | N/A | 0 / 3 |
| **Execution Time** | `0.0013s` (scripted regex) | `1.7657s` (local verification suite) + LLM agent turns (model/API latency) |
| **Cost** | \$0 | LLM token cost (varies by model & repo size) |

## Honest Limitations
- This is a **small, 3-vulnerability synthetic Python benchmark**, not a large-scale public CVE corpus (e.g., OWASP Benchmark or Juliet).
- `code-red` is significantly slower and costs LLM tokens compared to deterministic SAST (`bandit`/`semgrep`), so it should complement—not replace—fast SAST in CI.
