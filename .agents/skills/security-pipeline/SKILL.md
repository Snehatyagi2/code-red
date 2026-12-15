---
name: security-pipeline
description: >-
  Orchestrates an automated multi-agent security pipeline: Red-Team Hacker
  audits and lists vulnerabilities, Cybersecurity Expert fixes them, and
  Red-Team Hacker re-verifies all fixes. Use when the user asks to run the
  automated multi-agent security audit and fix workflow.
---

# Automated Multi-Agent Security Pipeline

This skill runs a 3-phase automated workflow using `run_workflow`:

1. **Red-Team Audit**: Spawns a read-only hacker agent (20+ years experience)
   to scan the workspace and return a structured JSON list of vulnerabilities.
2. **Cybersecurity Remediation**: Pipelines each vulnerability to a
   cybersecurity expert agent (25+ years experience) that patches the code and
   runs tests.
3. **Re-Verification**: Resumes the original hacker agent to inspect the patches
   and confirm all vulnerabilities are resolved.

## Steps

1. Run the workflow script with `run_workflow`:
   - `ScriptPath`: `<workspace>/.agents/skills/security-pipeline/scripts/security_audit_fix.py`
   - `Description`: `"Multi-agent security audit, fix, and verification pipeline"`
2. Summarize the findings, applied fixes, and verification outcome from the
   workflow output.
