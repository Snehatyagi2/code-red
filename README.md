# Multi-Agent Security Workflow (`code-red`) for Antigravity

A shareable multi-agent security auditing, remediation, and verification setup for **Google Antigravity**.

## What's Included

- **`.agents/skills/code-red/SKILL.md`** — Three-agent security workflow (**Red Team** → **Blue Team** → **Verification** → **Re-Attack** → **Mediator**, max 3 rounds).
- **`.agents/skills/red-team-auditor/SKILL.md`** — Read-only offensive security researcher (20+ years experience) persona.
- **`.agents/skills/security-fixer/SKILL.md`** — Principal cybersecurity engineer (25+ years experience) persona.
- **`.agents/skills/security-pipeline/SKILL.md`** + **`scripts/security_audit_fix.py`** — Automated `run_workflow` script for Audit → Fix → Re-Verify.
- **`install.ps1` / `install.sh`** — Cross-platform installers to register `code-red` globally in `~/.gemini/config/` on any machine (non-destructively backs up existing `GEMINI.md`).

## Usage

### Option A: Install Globally on Any Computer
**Windows (PowerShell):**
```powershell
.\install.ps1
```

**macOS / Linux:**
```bash
chmod +x install.sh && ./install.sh
```

Then open **any** workspace in Antigravity and start a message with:
- `code red` (audits current workspace)
- `code red <path>` (audits a specific path)
- `/code-red` (slash-command fallback)

### Option B: Use Per-Repository
Copy `.agents/` and `AGENTS.md` into any project repository so teammates get the workflow automatically when they clone it.
