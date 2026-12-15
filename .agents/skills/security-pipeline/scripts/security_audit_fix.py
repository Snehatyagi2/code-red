"""Automated multi-agent security pipeline: Red-Team Audit -> Fix -> Verify."""

VULN_LIST_SCHEMA = {
    "type": "array",
    "items": {
        "type": "object",
        "properties": {
            "id": {"type": "string"},
            "severity": {"type": "string", "enum": ["critical", "high", "medium", "low"]},
            "file": {"type": "string"},
            "lines": {"type": "string"},
            "title": {"type": "string"},
            "description": {"type": "string"},
            "remediation": {"type": "string"},
        },
        "required": ["id", "severity", "file", "lines", "title", "description", "remediation"],
    },
}

FIX_RESULT_SCHEMA = {
    "type": "object",
    "properties": {
        "id": {"type": "string"},
        "status": {"type": "string", "enum": ["fixed", "skipped", "blocked"]},
        "files_modified": {"type": "array", "items": {"type": "string"}},
        "summary": {"type": "string"},
    },
    "required": ["id", "status", "files_modified", "summary"],
}

VERIFY_SCHEMA = {
    "type": "object",
    "properties": {
        "all_fixed": {"type": "boolean"},
        "remaining_issues": {"type": "array", "items": {"type": "string"}},
        "notes": {"type": "string"},
    },
    "required": ["all_fixed", "remaining_issues", "notes"],
}

target_dir = WORKSPACES[0] if WORKSPACES else "."

# Keep the hacker agent alive across Phase 1 and Phase 3 so it remembers its own findings.
hacker = agent(
    prompt=(
        "You are an offensive security researcher / ethical hacker with 20+ years of experience. "
        "Follow the red-team-auditor skill guidelines: never modify files; only inspect and report "
        "verified vulnerabilities with exact file paths and line ranges."
    ),
    role="Red-Team Hacker (20+ yrs)",
)

phase("1. Red-Team Audit")
vulns = await hacker(
    f"Audit the codebase at {target_dir} for security vulnerabilities. "
    "Return a JSON array of all confirmed vulnerabilities (or [] if none).",
    schema=VULN_LIST_SCHEMA,
)
log(f"Red-Team Hacker found {len(vulns)} vulnerability(ies).")
for v in vulns:
    log(f"  [{v['severity'].upper()}] {v['id']}: {v['title']} ({v['file']}:{v['lines']})")

if not vulns:
    log("No vulnerabilities found. Skipping remediation and verification.")
else:
    phase("2. Cybersecurity Remediation")
    # Run sequentially via pipeline() so edits in the same workspace do not conflict.
    fixes = await pipeline(
        vulns,
        lambda v: agent(
            prompt=(
                "You are a principal cybersecurity engineer with 25+ years of experience. "
                "Follow the security-fixer skill guidelines.\n\n"
                f"Fix this vulnerability in {target_dir}:\n"
                f"- ID: {v['id']}\n"
                f"- Severity: {v['severity']}\n"
                f"- Location: {v['file']}:{v['lines']}\n"
                f"- Title: {v['title']}\n"
                f"- Description: {v['description']}\n"
                f"- Suggested Remediation: {v['remediation']}\n\n"
                "Apply a clean fix, add/update tests if appropriate, and run relevant tests."
            ),
            schema=FIX_RESULT_SCHEMA,
            role=f"Fix {v['id']}: {v['title'][:30]}",
        ),
    )
    for f in fixes:
        log(f"  [{f['status'].upper()}] {f['id']}: {f['summary']}")

    phase("3. Red-Team Re-Verification")
    verification = await hacker(
        "The cybersecurity engineer applied these fixes:\n"
        f"{fixes}\n\n"
        "Re-inspect all modified files in the workspace. Confirm whether every vulnerability you "
        "reported is fully resolved without introducing new security regressions.",
        schema=VERIFY_SCHEMA,
    )
    log(f"All fixed: {verification['all_fixed']}")
    if verification["remaining_issues"]:
        log(f"Remaining issues: {verification['remaining_issues']}")
    log(f"Verification notes: {verification['notes']}")

del hacker
