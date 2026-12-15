#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONFIG_ROOT="${HOME}/.gemini/config"
SKILL_DIR="${CONFIG_ROOT}/skills/code-red"
RULES_FILE="${CONFIG_ROOT}/GEMINI.md"

mkdir -p "${SKILL_DIR}"
cp "${SCRIPT_DIR}/.agents/skills/code-red/SKILL.md" "${SKILL_DIR}/SKILL.md"

read -r -d '' TRIGGER_RULE <<'EOF' || true

## Code Red Workflow Trigger

- **Exact Start-of-Message Trigger:** When a user message begins with the exact phrase `code red` (case-insensitive), optionally followed by a target path (`code red <path>`), or invokes `/code-red`, immediately activate and follow the global `code-red` skill (`~/.gemini/config/skills/code-red/SKILL.md`).
- **No Mid-Sentence Triggering:** Do **NOT** trigger the workflow when `code red` appears mid-sentence or in normal conversation (for example: `"the server is in code red status"` must NOT trigger it).
- **Target Default:** If no `<path>` argument is provided, default to the current workspace root.
- **Mandatory First Action:** Upon triggering, immediately print the target path, detected stack, and execution plan, and **wait for explicit user confirmation** per Section B (Preconditions) before creating a branch or making any edits.
EOF

if [[ -f "${RULES_FILE}" ]]; then
  if ! grep -q "Code Red Workflow Trigger" "${RULES_FILE}"; then
    cp "${RULES_FILE}" "${RULES_FILE}.bak-$(date +%Y%m%d-%H%M%S)"
    printf "%s\n" "${TRIGGER_RULE}" >> "${RULES_FILE}"
    echo "Backed up existing GEMINI.md and appended Code Red trigger rule."
  else
    echo "GEMINI.md already contains Code Red Workflow Trigger."
  fi
else
  printf "# Global Antigravity Rules\n%s\n" "${TRIGGER_RULE}" > "${RULES_FILE}"
  echo "Created ${RULES_FILE}"
fi

echo "Installed global code-red skill to ${SKILL_DIR}/SKILL.md"
