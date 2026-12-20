# Multi-Agent Security Environment (Claude Code)

This repository includes role-based security skills in `.agents/skills/`:

- **Code Red (`code-red`)** (`.agents/skills/code-red/SKILL.md`):
  - **`code red`** (or `code red <path>`, `/code-red`): **3-agent** `standard` mode (**Red Team → Blue Team → Verification → Re-Attack → Mediator**, max 3 rounds) for simple security issues.
  - **`code red ultra`** (or `code red ultra <path>`, `/code-red-ultra`): **9-agent** `defense-grade` mode (**4 Red Team + 4 Blue Team + 1 Mediator**, max 3 rounds) for important/mission-critical projects.
- **Red-Team Auditor** (`.agents/skills/red-team-auditor/SKILL.md`): Read-only offensive security researcher.
- **Security Fixer** (`.agents/skills/security-fixer/SKILL.md`): Principal cybersecurity engineer.

## Trigger Rules

- **Exact Start-of-Message Triggers:**
  - `code red` (or `code red <path>` / `/code-red`) → `standard` (3-agent) mode.
  - `code red ultra` (or `code red ultra <path>` / `/code-red-ultra`) → `defense-grade` (9-agent) mode.
- **No Mid-Sentence Triggering:** Do **NOT** trigger when `code red` appears mid-sentence.
- **Mandatory First Action:** Print target path, detected stack, and execution plan, and **wait for explicit user confirmation** before creating a branch or editing files.
