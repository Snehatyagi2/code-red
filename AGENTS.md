# Multi-Agent Security Environment

This workspace is configured with role-based Antigravity skills for automated security auditing, remediation, and verification:

- **Code Red (`code-red`)** (`.agents/skills/code-red/SKILL.md`):
  - **`code red`** (or `code red <path>`, `/code-red`): **3-agent** `standard` mode (**Red Team → Blue Team → Verification → Re-Attack → Mediator**, max 3 rounds) for simple security issues.
  - **`code red ultra`** (or `code red ultra <path>`, `/code-red-ultra`): **9-agent** `defense-grade` mode (**4 Red Team + 4 Blue Team + 1 Mediator**, max 3 rounds) for important/mission-critical projects.
- **Red-Team Auditor** (`.agents/skills/red-team-auditor/SKILL.md`): Read-only offensive security researcher that discovers and documents vulnerabilities.
- **Security Fixer** (`.agents/skills/security-fixer/SKILL.md`): Principal cybersecurity engineer that patches vulnerabilities and runs tests.
- **Security Pipeline** (`.agents/skills/security-pipeline/SKILL.md`): 3-phase `run_workflow` automation (`scripts/security_audit_fix.py`) that runs **Audit → Fix → Re-Verify**.

## How to Run

- **Interactive 3-agent loop (simple issues):** Type `code red` at the start of a message (or `/code-red`).
- **Interactive 9-agent loop (important projects):** Type `code red ultra` at the start of a message (or `/code-red-ultra`).
- **Automated `run_workflow` pipeline:** Ask the agent to *"Run the security-pipeline workflow"*.
- **Scheduled runs:** Use `/schedule` in Antigravity for recurring cron runs.
