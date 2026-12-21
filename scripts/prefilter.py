"""Deterministic zero-token AST & pattern pre-filter with SHA-256 file caching."""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import pathlib
import re
import shutil
import subprocess
import sys
from typing import Any

SKIP_DIRS = {".git", ".code-red", "__pycache__", "node_modules", ".venv", "venv", "out", ".next"}
JS_TS_SUFFIXES = {".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx"}
SCAN_SUFFIXES = {".py", ".json", ".yml", ".yaml", ".env"} | JS_TS_SUFFIXES
SECRET_PATTERNS = [
    ("HARDCODED_AWS_KEY", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("HARDCODED_GH_TOKEN", re.compile(r"ghp_[A-Za-z0-9]{36}")),
    ("HARDCODED_PRIVATE_KEY", re.compile(r"-----BEGIN (?:RSA|EC|OPENSSH) PRIVATE KEY-----")),
]
JS_TS_PATTERNS = [
    ("JS-EVAL-EXEC", "High", "CWE-95", re.compile(r"\b(?:eval|new\s+Function)\s*\("), "Dynamic JS code execution (eval / new Function)"),
    ("JS-DANGEROUS-HTML", "High", "CWE-79", re.compile(r"\bdangerouslySetInnerHTML\b"), "Unescaped HTML injection sink (dangerouslySetInnerHTML)"),
    ("JS-CLIPBOARD-READ", "Low", "CWE-250", re.compile(r"""["']clipboard-read["']"""), "Over-privileged clipboard-read permission request"),
]
CI_MUTABLE_ACTION_RE = re.compile(
    r"uses:\s*[A-Za-z0-9_.-]+/[A-Za-z0-9_./-]+@(?!([0-9a-fA-F]{40})\b)[A-Za-z0-9_.-]+"
)


class _PythonAstScanner(ast.NodeVisitor):
    """AST visitor for common Python security anti-patterns."""

    def __init__(self, rel_path: str) -> None:
        self.rel_path = rel_path
        self.findings: list[dict[str, Any]] = []
        self._tainted_sql_vars: set[str] = set()
        self._has_path_guard = False

    def _add(self, rule_id: str, severity: str, cwe: str, line: int, detail: str) -> None:
        self.findings.append(
            {
                "rule_id": rule_id,
                "severity": severity,
                "cwe": cwe,
                "file": self.rel_path,
                "line": line,
                "detail": detail,
            }
        )

    @staticmethod
    def _is_dynamic_sql(node: ast.AST) -> bool:
        if isinstance(node, ast.JoinedStr):
            text = "".join(v.value for v in node.values if isinstance(v, ast.Constant) and isinstance(v.value, str))
            return bool(re.search(r"\b(SELECT|INSERT|UPDATE|DELETE)\b", text, re.IGNORECASE))
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Mod, ast.Add)):
            return True
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "format":
            return True
        return False

    def visit_Assign(self, node: ast.Assign) -> None:
        if self._is_dynamic_sql(node.value):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    self._tainted_sql_vars.add(target.id)
        self.generic_visit(node)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        prev_guard = self._has_path_guard
        source_calls = {
            n.func.attr
            for n in ast.walk(node)
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
        }
        self._has_path_guard = "commonpath" in source_calls or "startswith" in source_calls
        self.generic_visit(node)
        self._has_path_guard = prev_guard

    def visit_Call(self, node: ast.Call) -> None:
        func = node.func
        # 1. SQL injection via execute()
        if isinstance(func, ast.Attribute) and func.attr == "execute" and node.args:
            arg0 = node.args[0]
            if self._is_dynamic_sql(arg0) or (
                isinstance(arg0, ast.Name) and arg0.id in self._tainted_sql_vars
            ):
                self._add("AST-SQLI", "Critical", "CWE-89", node.lineno, "Dynamic SQL passed to execute()")

        # 2. Weak hash (MD5 / SHA1)
        if isinstance(func, ast.Attribute) and func.attr in {"md5", "sha1"}:
            if isinstance(func.value, ast.Name) and func.value.id == "hashlib":
                self._add("AST-WEAK-HASH", "Medium", "CWE-327", node.lineno, f"hashlib.{func.attr}() used")

        # 3. Path join without containment guard (skip test helper fixtures)
        is_test_file = pathlib.Path(self.rel_path).name.startswith("test_") or pathlib.Path(self.rel_path).name.endswith("_test.py")
        if isinstance(func, ast.Attribute) and func.attr == "join" and not self._has_path_guard and not is_test_file:
            if isinstance(func.value, ast.Attribute) and func.value.attr == "path":
                self._add(
                    "AST-PATH-JOIN",
                    "High",
                    "CWE-22",
                    node.lineno,
                    "os.path.join() used without commonpath/prefix containment check",
                )

        # 4. Unsafe shell=True / eval / exec / pickle.loads
        if isinstance(func, ast.Name) and func.id in {"eval", "exec"}:
            self._add("AST-CODE-EXEC", "High", "CWE-95", node.lineno, f"Unsafe {func.id}() call")
        if isinstance(func, ast.Attribute) and func.attr == "loads":
            if isinstance(func.value, ast.Name) and func.value.id == "pickle":
                self._add("AST-PICKLE", "High", "CWE-502", node.lineno, "Unsafe pickle.loads() deserialization")
        if isinstance(func, ast.Attribute) and func.attr in {"run", "Popen", "call"}:
            for kw in node.keywords:
                if kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                    self._add("AST-SHELL-TRUE", "High", "CWE-78", node.lineno, "subprocess called with shell=True")

        self.generic_visit(node)


def _scan_js_ts(rel: str, text: str) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    for idx, line in enumerate(text.splitlines(), start=1):
        for rule_id, severity, cwe, pattern, detail in JS_TS_PATTERNS:
            if pattern.search(line):
                findings.append(
                    {"rule_id": rule_id, "severity": severity, "cwe": cwe, "file": rel, "line": idx, "detail": detail}
                )
    return findings


def _scan_web_config(rel: str, name: str, text: str) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    if name == "vercel.json":
        for idx, line in enumerate(text.splitlines(), start=1):
            if "'unsafe-inline'" in line or "'unsafe-eval'" in line:
                findings.append(
                    {
                        "rule_id": "CFG-CSP-UNSAFE",
                        "severity": "Medium",
                        "cwe": "CWE-693",
                        "file": rel,
                        "line": idx,
                        "detail": "CSP allows 'unsafe-inline' or 'unsafe-eval' in vercel.json",
                    }
                )
    elif name.startswith("next.config.") and not re.search(r"poweredByHeader\s*:\s*false", text):
        findings.append(
            {
                "rule_id": "CFG-NEXT-POWERED-BY",
                "severity": "Low",
                "cwe": "CWE-200",
                "file": rel,
                "line": 1,
                "detail": "next.config does not disable X-Powered-By (poweredByHeader: false)",
            }
        )
    return findings


def _scan_ci_workflow(rel: str, text: str) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    for idx, line in enumerate(text.splitlines(), start=1):
        if re.search(r"\bpull_request_target\b", line):
            findings.append(
                {
                    "rule_id": "CI-PULL-REQUEST-TARGET",
                    "severity": "High",
                    "cwe": "CWE-829",
                    "file": rel,
                    "line": idx,
                    "detail": "Workflow uses pull_request_target trigger",
                }
            )
        if CI_MUTABLE_ACTION_RE.search(line):
            findings.append(
                {
                    "rule_id": "CI-MUTABLE-ACTION-TAG",
                    "severity": "Low",
                    "cwe": "CWE-1104",
                    "file": rel,
                    "line": idx,
                    "detail": "GitHub Action uses mutable tag instead of pinned 40-char commit SHA",
                }
            )
    return findings


def scan_file(path: pathlib.Path, root: pathlib.Path) -> list[dict[str, Any]]:
    rel = path.relative_to(root).as_posix()
    text = path.read_text(encoding="utf-8", errors="replace")
    findings: list[dict[str, Any]] = []

    # Secret pattern check (line number only — never log secret values)
    for idx, line in enumerate(text.splitlines(), start=1):
        for rule_id, pattern in SECRET_PATTERNS:
            if pattern.search(line):
                findings.append(
                    {
                        "rule_id": rule_id,
                        "severity": "Critical",
                        "cwe": "CWE-798",
                        "file": rel,
                        "line": idx,
                        "detail": "Potential hardcoded secret (value redacted)",
                    }
                )

    if path.suffix == ".py":
        try:
            tree = ast.parse(text, filename=rel)
            visitor = _PythonAstScanner(rel)
            visitor.visit(tree)
            findings.extend(visitor.findings)
        except SyntaxError:
            pass
    elif path.suffix in JS_TS_SUFFIXES:
        findings.extend(_scan_js_ts(rel, text))

    if path.name == "vercel.json" or path.name.startswith("next.config."):
        findings.extend(_scan_web_config(rel, path.name, text))

    if rel.startswith(".github/workflows/") and path.suffix in {".yml", ".yaml"}:
        findings.extend(_scan_ci_workflow(rel, text))

    return findings


def run_prefilter(target_dir: pathlib.Path, cache_file: pathlib.Path | None = None) -> dict[str, Any]:
    cache: dict[str, Any] = {}
    if cache_file and cache_file.exists():
        try:
            cache = json.loads(cache_file.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            cache = {}

    new_cache: dict[str, Any] = {}
    all_findings: list[dict[str, Any]] = []
    cache_hits = 0
    scanned_files = 0

    for path in sorted(target_dir.rglob("*")):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.suffix not in SCAN_SUFFIXES:
            continue

        rel = path.relative_to(target_dir).as_posix()
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        cached_entry = cache.get(rel)
        if cached_entry and cached_entry.get("sha256") == digest:
            findings = cached_entry["findings"]
            cache_hits += 1
        else:
            findings = scan_file(path, target_dir)
            scanned_files += 1

        new_cache[rel] = {"sha256": digest, "findings": findings}
        all_findings.extend(findings)

    if cache_file:
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        cache_file.write_text(json.dumps(new_cache, indent=2), encoding="utf-8")

    optional_tools = {
        tool: bool(shutil.which(tool)) for tool in ("semgrep", "bandit", "pip-audit", "npm")
    }
    return {
        "target": str(target_dir),
        "scanned_files": scanned_files,
        "cache_hits": cache_hits,
        "optional_tools_available": optional_tools,
        "finding_count": len(all_findings),
        "findings": all_findings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Code Red deterministic AST & secret pre-filter")
    parser.add_argument("target", nargs="?", default=".", help="Directory to scan")
    parser.add_argument("--cache", default="", help="Optional cache JSON path (e.g. .code-red/cache.json)")
    parser.add_argument("--out", default="", help="Optional output JSON path")
    parser.add_argument("--fail-on-findings", action="store_true", help="Exit 1 if any finding is detected")
    args = parser.parse_args(argv)

    target_dir = pathlib.Path(args.target).resolve()
    if not target_dir.is_dir():
        print(f"Target directory not found: {target_dir}", file=sys.stderr)
        return 2

    cache_path = pathlib.Path(args.cache).resolve() if args.cache else None
    result = run_prefilter(target_dir, cache_path)
    output_json = json.dumps(result, indent=2)

    if args.out:
        out_path = pathlib.Path(args.out).resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(output_json, encoding="utf-8")
    else:
        print(output_json)

    if args.fail_on_findings and result["finding_count"] > 0:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
