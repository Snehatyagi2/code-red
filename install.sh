#!/usr/bin/env bash
set -euo pipefail

VERSION="1.1.0"
BEGIN_MARKER="<!-- code-red:begin v${VERSION} -->"
END_MARKER="<!-- code-red:end v${VERSION} -->"

DRY_RUN=0
UNINSTALL=0
CONFIG_ROOT=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run)
      DRY_RUN=1
      shift
      ;;
    --uninstall)
      UNINSTALL=1
      shift
      ;;
    --config-root)
      if [[ $# -lt 2 || -z "$2" ]]; then
        echo "Error: --config-root requires a non-empty path" >&2
        exit 1
      fi
      CONFIG_ROOT="$2"
      shift 2
      ;;
    -h|--help)
      echo "Usage: $0 [--dry-run] [--uninstall] [--config-root <path>]"
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      exit 1
      ;;
  esac
done

if [[ -z "${CONFIG_ROOT}" ]]; then
  if [[ -z "${HOME:-}" ]]; then
    echo "Error: HOME is not set. Pass --config-root explicitly." >&2
    exit 1
  fi
  CONFIG_ROOT="${HOME}/.gemini/config"
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SOURCE_SKILL="${SCRIPT_DIR}/.agents/skills/code-red/SKILL.md"
SKILL_DIR="${CONFIG_ROOT}/skills/code-red"
SKILL_TARGET="${SKILL_DIR}/SKILL.md"
RULES_FILE="${CONFIG_ROOT}/GEMINI.md"

backup_file() {
  local target="$1"
  local stamp
  stamp="$(date +%Y%m%d-%H%M%S)"
  cp "${target}" "${target}.bak-${stamp}"
  echo "Backed up ${target} -> ${target}.bak-${stamp}"
}

read -r -d '' TRIGGER_BLOCK <<EOF || true
${BEGIN_MARKER}
## Code Red Workflow Trigger

- **Exact Start-of-Message Triggers:**
  - \`code red\` (or \`code red <path>\` / \`/code-red\`): For simple security issues — activate \`code-red\` (\`~/.gemini/config/skills/code-red/SKILL.md\`) in **\`standard\` (3-agent)** mode.
  - \`code red ultra\` (or \`code red ultra <path>\` / \`/code-red-ultra\`): For important or mission-critical projects — activate \`code-red\` in **\`defense-grade\` (9-agent)** mode.
  - Match case-insensitively at the start of the message (check \`code red ultra\` before \`code red\`).
- **No Mid-Sentence Triggering:** Do **NOT** trigger the workflow when \`code red\` appears mid-sentence or in normal conversation (for example: \`"the server is in code red status"\` must NOT trigger it).
- **Target Default:** If no \`<path>\` argument is provided, default to the current workspace root.
- **Mandatory First Action:** Upon triggering, immediately print the target path, detected stack, and execution plan, and **wait for explicit user confirmation** per Section B (Preconditions) before creating a branch or making any edits.
${END_MARKER}
EOF

if [[ "${UNINSTALL}" -eq 1 ]]; then
  if [[ -d "${SKILL_DIR}" ]]; then
    if [[ "${DRY_RUN}" -eq 1 ]]; then
      echo "[DRY-RUN] Would remove ${SKILL_DIR}"
    else
      rm -rf "${SKILL_DIR}"
      echo "Removed ${SKILL_DIR}"
    fi
  else
    echo "Skill directory not found: ${SKILL_DIR}"
  fi

  if [[ -f "${RULES_FILE}" ]]; then
    if grep -qE "<!-- code-red:begin v[^>]+ -->" "${RULES_FILE}"; then
      if [[ "${DRY_RUN}" -eq 1 ]]; then
        echo "[DRY-RUN] Would remove code-red trigger block from ${RULES_FILE}"
      else
        backup_file "${RULES_FILE}"
        python3 - "${RULES_FILE}" <<'PYEOF'
import pathlib, re, sys
p = pathlib.Path(sys.argv[1])
text = p.read_text(encoding="utf-8")
updated = re.sub(r"\n?<!-- code-red:begin v[^>]+ -->.*?<!-- code-red:end v[^>]+ -->\n?", "\n", text, flags=re.DOTALL).strip()
if not updated or updated == "# Global Antigravity Rules":
    p.unlink()
    print(f"Removed empty {p}")
else:
    p.write_text(updated + "\n", encoding="utf-8")
    print(f"Removed code-red trigger block from {p}")
PYEOF
      fi
    else
      echo "No code-red trigger block found in ${RULES_FILE}"
    fi
  fi
  exit 0
fi

if [[ ! -f "${SOURCE_SKILL}" ]]; then
  echo "Error: Source skill not found: ${SOURCE_SKILL}" >&2
  exit 1
fi

if [[ "${DRY_RUN}" -eq 1 ]]; then
  echo "[DRY-RUN] Would ensure directory ${SKILL_DIR}"
  echo "[DRY-RUN] Would copy ${SOURCE_SKILL} -> ${SKILL_TARGET}"
  if [[ -f "${RULES_FILE}" ]]; then
    echo "[DRY-RUN] Would backup and update ${RULES_FILE} with ${BEGIN_MARKER}"
  else
    echo "[DRY-RUN] Would create ${RULES_FILE} with ${BEGIN_MARKER}"
  fi
  exit 0
fi

mkdir -p "${SKILL_DIR}"
if [[ -f "${SKILL_TARGET}" ]] && ! cmp -s "${SOURCE_SKILL}" "${SKILL_TARGET}"; then
  backup_file "${SKILL_TARGET}"
fi
cp "${SOURCE_SKILL}" "${SKILL_TARGET}"
echo "Installed global code-red skill to ${SKILL_TARGET}"

if [[ -f "${RULES_FILE}" ]]; then
  if grep -qE "<!-- code-red:begin v[^>]+ -->" "${RULES_FILE}"; then
    if ! grep -qF "${BEGIN_MARKER}" "${RULES_FILE}"; then
      backup_file "${RULES_FILE}"
      python3 - "${RULES_FILE}" "${TRIGGER_BLOCK}" <<'PYEOF'
import pathlib, re, sys
p = pathlib.Path(sys.argv[1])
block = sys.argv[2].strip()
text = p.read_text(encoding="utf-8")
updated = re.sub(r"<!-- code-red:begin v[^>]+ -->.*?<!-- code-red:end v[^>]+ -->", block, text, flags=re.DOTALL)
p.write_text(updated, encoding="utf-8")
PYEOF
      echo "Updated code-red trigger block (v${VERSION}) in ${RULES_FILE}"
    else
      echo "GEMINI.md already up to date (v${VERSION})."
    fi
  elif grep -q "Code Red Workflow Trigger" "${RULES_FILE}"; then
    backup_file "${RULES_FILE}"
    python3 - "${RULES_FILE}" "${TRIGGER_BLOCK}" <<'PYEOF'
import pathlib, re, sys
p = pathlib.Path(sys.argv[1])
block = sys.argv[2].strip()
text = p.read_text(encoding="utf-8")
updated = re.sub(r"## Code Red Workflow Trigger.*?(?=\n## |\Z)", block, text, flags=re.DOTALL)
p.write_text(updated, encoding="utf-8")
PYEOF
    echo "Migrated legacy trigger block to v${VERSION} in ${RULES_FILE}"
  else
    backup_file "${RULES_FILE}"
    printf "\n%s\n" "${TRIGGER_BLOCK}" >> "${RULES_FILE}"
    echo "Appended code-red trigger block (v${VERSION}) to ${RULES_FILE}"
  fi
else
  printf "# Global Antigravity Rules\n\n%s\n" "${TRIGGER_BLOCK}" > "${RULES_FILE}"
  echo "Created ${RULES_FILE} (v${VERSION})"
fi
