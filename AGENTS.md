# Multi-Agent Security Environment

This workspace is configured with role-based Antigravity skills for automated security auditing and remediation:

- **Red-Team Auditor** (`.agents/skills/red-team-auditor/SKILL.md`): Read-only offensive security researcher (20+ years experience) that discovers and documents vulnerabilities.
- **Security Fixer** (`.agents/skills/security-fixer/SKILL.md`): Principal cybersecurity engineer (25+ years experience) that patches vulnerabilities and runs tests.
- **Security Pipeline** (`.agents/skills/security-pipeline/SKILL.md`): 3-phase `run_workflow` automation (`scripts/security_audit_fix.py`) that runs **Audit → Fix → Re-Verify**.

## How to Run

- **On demand**: Ask the agent to *"Run the security-pipeline workflow"*.
- **Automated schedule**: Use `/schedule` in Antigravity to run the security pipeline on a recurring cron schedule (e.g., nightly).
