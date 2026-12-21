"""Automated test suite for code-red skills, workflow script, and installers."""

import ast
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent


class TestSkillSpecs(unittest.TestCase):
    """Validate skill markdown files and workflow scripts."""

    def test_code_red_skill_structure(self):
        skill = (REPO_ROOT / ".agents" / "skills" / "code-red" / "SKILL.md").read_text(encoding="utf-8")
        fm = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", skill, re.DOTALL)
        self.assertIsNotNone(fm, "Missing YAML frontmatter")
        self.assertIn("name: code-red", fm.group(1))
        self.assertIn("description:", fm.group(1))

        for section in [
            "## A. Scope and Authorization",
            "## B. Preconditions",
            "## C. Red Team",
            "## D. Blue Team",
            "## E. Verification",
            "## F. Re-Attack",
            "## G. Mediator",
            "## H. Guardrails",
            "## I. Final Report",
        ]:
            self.assertIn(section, skill)

        for marker in [
            "Red Team",
            "Blue Team",
            "Mediator",
            "Maximum 3 rounds",
            ".code-red/MEDIATOR_NOTES.md",
            "Beginner Explanation",
            "Optional Google Docs Integration",
            "Hacker Attack Log",
            "Security Expert Defense Log",
            "Zero-Token Pre-Filter",
            "Token-Minimized",
            "defense-grade",
            "Red Team Lead",
            "Red Team Specialist 1",
            "Red Team Specialist 2",
            "Red Team Specialist 3",
            "Blue Team Lead",
            "Blue Team Specialist 1",
            "Blue Team Specialist 2",
            "Blue Team Specialist 3",
            "CVSS v4.0",
            "MITRE ATT&CK",
            "OWASP ASVS L3",
            "Residual Risk",
            "code red ultra",
            ".code-red/CODE_RED_RESULTS.md",
            "Vulnerabilities Found by Red Team",
            "How Team Blue Fixed Them",
            "Security Posture & Verification Report",
            "Remaining Areas & Open Risks",
        ]:
            self.assertIn(marker, skill)

    def test_example_config_is_valid_json(self):
        import json

        cfg = json.loads((REPO_ROOT / ".code-red.config.example.json").read_text(encoding="utf-8"))
        self.assertEqual(cfg["assurance_level"], "standard")
        self.assertFalse(cfg["google_docs"]["enabled"])
        self.assertTrue(cfg["beginner_explanations"])
        self.assertEqual(cfg["max_rounds"], 3)
        self.assertTrue(cfg["token_optimization"]["prefilter_with_local_scanners"])
        self.assertTrue(cfg["token_optimization"]["compact_handoff"])


class TestPrefilter(unittest.TestCase):
    """Test deterministic AST pre-filter and SHA-256 caching."""

    def test_prefilter_detects_vulnerable_and_clears_patched_with_cache(self):
        import json
        import sys

        sys.path.insert(0, str(REPO_ROOT / "scripts"))
        import prefilter  # noqa: E402

        vuln_dir = REPO_ROOT / "examples" / "vulnerable-notes-app"
        patched_dir = vuln_dir / "patched"

        with tempfile.TemporaryDirectory() as tmp:
            cache_file = pathlib.Path(tmp) / "cache.json"
            res1 = prefilter.run_prefilter(patched_dir, cache_file)
            self.assertEqual(res1["finding_count"], 0, json.dumps(res1))
            self.assertEqual(res1["cache_hits"], 0)
            self.assertGreater(res1["scanned_files"], 0)

            # Second run on unchanged files must hit cache
            res2 = prefilter.run_prefilter(patched_dir, cache_file)
            self.assertEqual(res2["scanned_files"], 0)
            self.assertEqual(res2["cache_hits"], res1["scanned_files"])

        # Vulnerable app (notes_service.py) must catch all 3 planted issues
        vuln_findings = prefilter.scan_file(vuln_dir / "notes_service.py", vuln_dir)
        rule_ids = {f["rule_id"] for f in vuln_findings}
        self.assertEqual(rule_ids, {"AST-SQLI", "AST-PATH-JOIN", "AST-WEAK-HASH"})

    def test_prefilter_detects_js_ts_config_and_ci_patterns(self):
        import sys

        sys.path.insert(0, str(REPO_ROOT / "scripts"))
        import prefilter  # noqa: E402

        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "src").mkdir()
            (root / ".github" / "workflows").mkdir(parents=True)
            (root / "src" / "Page.tsx").write_text(
                '<div dangerouslySetInnerHTML={{ __html: userBio }} />\n', encoding="utf-8"
            )
            (root / "demo.mjs").write_text(
                'const perm = "clipboard-read";\neval("1+1");\n', encoding="utf-8"
            )
            (root / "vercel.json").write_text(
                '{"headers":[{"value":"script-src \'self\' \'unsafe-inline\'"}]}\n', encoding="utf-8"
            )
            (root / "next.config.ts").write_text(
                'export default { output: "export" };\n', encoding="utf-8"
            )
            (root / ".github" / "workflows" / "ci.yml").write_text(
                "on: pull_request_target\nsteps:\n  - uses: actions/checkout@v4\n", encoding="utf-8"
            )

            res = prefilter.run_prefilter(root)
            rule_ids = {f["rule_id"] for f in res["findings"]}
            self.assertEqual(
                rule_ids,
                {
                    "JS-DANGEROUS-HTML",
                    "JS-CLIPBOARD-READ",
                    "JS-EVAL-EXEC",
                    "CFG-CSP-UNSAFE",
                    "CFG-NEXT-POWERED-BY",
                    "CI-PULL-REQUEST-TARGET",
                    "CI-MUTABLE-ACTION-TAG",
                },
            )

    def test_other_skills_have_frontmatter(self):
        for name in ["red-team-auditor", "security-fixer", "security-pipeline"]:
            text = (REPO_ROOT / ".agents" / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
            fm = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", text, re.DOTALL)
            self.assertIsNotNone(fm, f"Missing frontmatter in {name}")
            self.assertIn(f"name: {name}", fm.group(1))

    def test_security_audit_fix_python_ast(self):
        script = (
            REPO_ROOT / ".agents" / "skills" / "security-pipeline" / "scripts" / "security_audit_fix.py"
        ).read_text(encoding="utf-8")
        wrapped = "async def _workflow():\n" + "\n".join("    " + line for line in script.splitlines())
        ast.parse(wrapped)


class TestInstallers(unittest.TestCase):
    """Test install.ps1 (Windows) and install.sh (POSIX/bash when available)."""

    def _run_ps(self, *args: str) -> subprocess.CompletedProcess:
        shell = shutil.which("pwsh") or shutil.which("powershell")
        self.assertIsNotNone(shell, "PowerShell not found")
        cmd = [shell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(REPO_ROOT / "install.ps1"), *args]
        return subprocess.run(cmd, capture_output=True, text=True, check=False)

    def _run_sh(self, *args: str) -> subprocess.CompletedProcess:
        bash = shutil.which("bash")
        self.assertIsNotNone(bash, "bash not found")
        cmd = [bash, str(REPO_ROOT / "install.sh"), *args]
        return subprocess.run(cmd, capture_output=True, text=True, check=False)

    @unittest.skipUnless(sys.platform.startswith("win") or shutil.which("pwsh"), "PowerShell required")
    def test_powershell_dry_run_install_upgrade_uninstall(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = pathlib.Path(tmp) / "config"

            # 1. Dry-run creates nothing
            res = self._run_ps("-DryRun", "-ConfigRoot", str(cfg))
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("[DRY-RUN]", res.stdout)
            self.assertFalse(cfg.exists())

            # 2. Clean install
            res = self._run_ps("-ConfigRoot", str(cfg))
            self.assertEqual(res.returncode, 0, res.stderr)
            gemini = cfg / "GEMINI.md"
            skill = cfg / "skills" / "code-red" / "SKILL.md"
            self.assertTrue(gemini.exists())
            self.assertTrue(skill.exists())
            self.assertIn("<!-- code-red:begin v1.1.0 -->", gemini.read_text(encoding="utf-8"))
            self.assertIn("code red ultra", gemini.read_text(encoding="utf-8"))

            # 3. Idempotent re-run
            res = self._run_ps("-ConfigRoot", str(cfg))
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertEqual(gemini.read_text(encoding="utf-8").count("<!-- code-red:begin"), 1)

            # 4. Upgrade from v0.9.0 preserves custom user rules and backs up GEMINI.md
            gemini.write_text(
                "# Custom Rules\nAlways write tests.\n\n"
                "<!-- code-red:begin v0.9.0 -->\nold content\n<!-- code-red:end v0.9.0 -->\n",
                encoding="utf-8",
            )
            res = self._run_ps("-ConfigRoot", str(cfg))
            self.assertEqual(res.returncode, 0, res.stderr)
            updated = gemini.read_text(encoding="utf-8")
            self.assertIn("Always write tests.", updated)
            self.assertIn("<!-- code-red:begin v1.1.0 -->", updated)
            self.assertNotIn("old content", updated)
            self.assertTrue(any(p.name.startswith("GEMINI.md.bak-") for p in cfg.iterdir()))

            # 5. Uninstall removes skill and code-red block, keeps custom user rules
            res = self._run_ps("-Uninstall", "-ConfigRoot", str(cfg))
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertFalse((cfg / "skills" / "code-red").exists())
            remaining = gemini.read_text(encoding="utf-8")
            self.assertIn("Always write tests.", remaining)
            self.assertNotIn("code-red:begin", remaining)

    @unittest.skipUnless(not sys.platform.startswith("win") and shutil.which("bash"), "POSIX bash required")
    def test_bash_dry_run_install_upgrade_uninstall(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = pathlib.Path(tmp) / "config"

            res = self._run_sh("--dry-run", "--config-root", str(cfg))
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("[DRY-RUN]", res.stdout)
            self.assertFalse(cfg.exists())

            res = self._run_sh("--config-root", str(cfg))
            self.assertEqual(res.returncode, 0, res.stderr)
            gemini = cfg / "GEMINI.md"
            skill = cfg / "skills" / "code-red" / "SKILL.md"
            self.assertTrue(gemini.exists())
            self.assertTrue(skill.exists())

            gemini.write_text(
                "# Custom Rules\nAlways write tests.\n\n"
                "<!-- code-red:begin v0.9.0 -->\nold content\n<!-- code-red:end v0.9.0 -->\n",
                encoding="utf-8",
            )
            res = self._run_sh("--config-root", str(cfg))
            self.assertEqual(res.returncode, 0, res.stderr)
            updated = gemini.read_text(encoding="utf-8")
            self.assertIn("Always write tests.", updated)
            self.assertIn("<!-- code-red:begin v1.1.0 -->", updated)
            self.assertNotIn("old content", updated)

            res = self._run_sh("--uninstall", "--config-root", str(cfg))
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertFalse((cfg / "skills" / "code-red").exists())
            self.assertIn("Always write tests.", gemini.read_text(encoding="utf-8"))
            self.assertNotIn("code-red:begin", gemini.read_text(encoding="utf-8"))

    @unittest.skipUnless(sys.platform.startswith("win") or shutil.which("pwsh"), "PowerShell required")
    def test_powershell_claude_and_codex_platforms(self):
        with tempfile.TemporaryDirectory() as tmp:
            claude_root = pathlib.Path(tmp) / "claude"
            res = self._run_ps("-Platform", "claude", "-ConfigRoot", str(claude_root))
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertTrue((claude_root / "CLAUDE.md").exists())
            self.assertTrue((claude_root / "skills" / "code-red" / "SKILL.md").exists())
            self.assertIn("code red ultra", (claude_root / "CLAUDE.md").read_text(encoding="utf-8"))

            codex_root = pathlib.Path(tmp) / "codex"
            res = self._run_ps("-Platform", "codex", "-ConfigRoot", str(codex_root))
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertTrue((codex_root / "AGENTS.md").exists())
            self.assertTrue((codex_root / "skills" / "code-red" / "SKILL.md").exists())
            self.assertIn("code red ultra", (codex_root / "AGENTS.md").read_text(encoding="utf-8"))

            import os

            env = os.environ.copy()
            env["USERPROFILE"] = tmp
            shell = shutil.which("pwsh") or shutil.which("powershell")
            dry_all = subprocess.run(
                [shell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(REPO_ROOT / "install.ps1"), "-DryRun", "-Platform", "all"],
                capture_output=True,
                text=True,
                check=False,
                env=env,
            )
            self.assertEqual(dry_all.returncode, 0, dry_all.stderr)
            self.assertIn("(antigravity)", dry_all.stdout)
            self.assertIn("(claude)", dry_all.stdout)
            self.assertIn("(codex)", dry_all.stdout)

        self.assertTrue((REPO_ROOT / "CLAUDE.md").exists())
        self.assertIn("code red ultra", (REPO_ROOT / "CLAUDE.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
