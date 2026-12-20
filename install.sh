#!/usr/bin/env bash
set -euo pipefail

VERSION="1.1.0"
BEGIN_MARKER="<!-- code-red:begin v${VERSION} -->"
END_MARKER="<!-- code-red:end v${VERSION} -->"

DRY_RUN=0
UNINSTALL=0
CONFIG_ROOT=""
PLATFORM="antigravity"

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
      CONFIG_ROOT="${2:-}"
      shift 2
      ;;
    --platform)
      PLATFORM="${2:-}"
      shift 2
      ;;
    -h|--help)
      echo "Usage: ./install.sh [--dry-run] [--uninstall] [--platform antigravity|claude|codex|all] [--config-root <path>]"
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      exit 1
      ;;
  esac
done

case "${PLATFORM}" in
  antigravity|claude|codex|all) ;;
  *)
    echo "Error: Unknown platform '${PLATFORM}'. Expected antigravity, claude, codex, or all." >&2
    exit 1
    ;;
esac

if [[ "${PLATFORM}" == "all" && -n "${CONFIG_ROOT}" ]]; then
  echo "Error: --config-root cannot be combined with --platform all." >&2
  exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SOURCE_SKILL="${SCRIPT_DIR}/.agents/skills/code-red/SKILL.md"

backup_file() {
  local target="$1"
  local stamp
  stamp="$(date +%Y%m%d-%H%M%S)"
  cp "${target}" "${target}.bak-${stamp}"
  echo "Backed up ${target} -> ${target}.bak-${stamp}"
}

install_for_platform() {
  local plat="$1"
  local root="${2}"
  local rules_name=""
  local header=""
  local display_path=""

  case "${plat}" in
    antigravity)
      root="${root:-${HOME}/.gemini/config}"
      rules_name="GEMINI.md"
      header="# Global Antigravity Rules"
      display_path="~/.gemini/config/skills/code-red/SKILL.md"
      ;;
    claude)
      root="${root:-${HOME}/.claude}"
      rules_name="CLAUDE.md"
      header="# Global Claude Code Rules"
      display_path="~/.claude/skills/code-red/SKILL.md"
      ;;
    codex)
      root="${root:-${HOME}/.codex}"
      rules_name="AGENTS.md"
      header="# Global Codex Rules"
      display_path="~/.codex/skills/code-red/SKILL.md"
      ;;
  esac

  local skill_dir="${root}/skills/code-red"
  local skill_target="${skill_dir}/SKILL.md"
  local rules_file="${root}/${rules_name}"

  local trigger_block
  read -r -d '' trigger_block <<EOF || true
${BEGIN_MARKER}
## Code Red Workflow Trigger

- **Exact Start-of-Message Triggers:**
  - \`code red\` (or \`code red <path>\` / \`/code-red\`): For simple security issues — activate \`code-red\` (\`${display_path}\`) in **\`standard\` (3-agent)** mode.
  - \`code red ultra\` (or \`code red ultra <path>\` / \`/code-red-ultra\`): For important or mission-critical projects — activate \`code-red\` in **\`defense-grade\` (9-agent)** mode.
  - Match case-insensitively at the start of the message (check \`code red ultra\` before \`code red\`).
- **No Mid-Sentence Triggering:** Do **NOT** trigger the workflow when \`code red\` appears mid-sentence or in normal conversation (for example: \`"the server is in code red status"\` must NOT trigger it).
- **Target Default:** If no \`<path>\` argument is provided, default to the current workspace root.
- **Mandatory First Action:** Upon triggering, immediately print the target path, detected stack, and execution plan, and **wait for explicit user confirmation** per Section B (Preconditions) before creating a branch or making any edits.
${END_MARKER}
EOF

  if [[ "${UNINSTALL}" -eq 1 ]]; then
    if [[ -d "${skill_dir}" ]]; then
      if [[ "${DRY_RUN}" -eq 1 ]]; then
        echo "[DRY-RUN] Would remove ${skill_dir}"
      else
        rm -rf "${skill_dir}"
        echo "Removed ${skill_dir}"
      fi
    else
      echo "Skill directory not found: ${skill_dir}"
    fi

    if [[ -f "${rules_file}" ]]; then
      if grep -qE "<!-- code-red:begin v[^>]+ -->" "${rules_file}"; then
        if [[ "${DRY_RUN}" -eq 1 ]]; then
          echo "[DRY-RUN] Would remove code-red trigger block from ${rules_file}"
        else
          backup_file "${rules_file}"
          python3 - "${rules_file}" "${header}" <<'PYEOF'
import pathlib, re, sys
p = pathlib.Path(sys.argv[1])
header = sys.argv[2]
text = p.read_text(encoding="utf-8")
updated = re.sub(r"\n?<!-- code-red:begin v[^>]+ -->.*?<!-- code-red:end v[^>]+ -->\n?", "\n", text, flags=re.DOTALL).strip()
if not updated or updated == header:
    p.unlink()
    print(f"Removed empty {p}")
else:
    p.write_text(updated + "\n", encoding="utf-8")
    print(f"Removed code-red trigger block from {p}")
PYEOF
        fi
      else
        echo "No code-red trigger block found in ${rules_file}"
      fi
    fi
    return
  fi

  if [[ "${DRY_RUN}" -eq 1 ]]; then
    echo "[DRY-RUN] (${plat}) Would ensure directory ${skill_dir}"
    echo "[DRY-RUN] (${plat}) Would copy ${SOURCE_SKILL} -> ${skill_target}"
    if [[ -f "${rules_file}" ]]; then
      echo "[DRY-RUN] (${plat}) Would backup and update ${rules_file} with ${BEGIN_MARKER}"
    else
      echo "[DRY-RUN] (${plat}) Would create ${rules_file} with ${BEGIN_MARKER}"
    fi
    return
  fi

  mkdir -p "${skill_dir}"
  if [[ -f "${skill_target}" ]] && ! cmp -s "${SOURCE_SKILL}" "${skill_target}"; then
    backup_file "${skill_target}"
  fi
  cp "${SOURCE_SKILL}" "${skill_target}"
  echo "Installed global code-red skill (${plat}) to ${skill_target}"

  if [[ -f "${rules_file}" ]]; then
    if grep -qE "<!-- code-red:begin v[^>]+ -->" "${rules_file}"; then
      if ! grep -qF "${BEGIN_MARKER}" "${rules_file}"; then
        backup_file "${rules_file}"
        python3 - "${rules_file}" "${trigger_block}" <<'PYEOF'
import pathlib, re, sys
p = pathlib.Path(sys.argv[1])
block = sys.argv[2].strip()
text = p.read_text(encoding="utf-8")
updated = re.sub(r"<!-- code-red:begin v[^>]+ -->.*?<!-- code-red:end v[^>]+ -->", block, text, flags=re.DOTALL)
p.write_text(updated, encoding="utf-8")
PYEOF
        echo "Updated code-red trigger block (v${VERSION}) in ${rules_file}"
      else
        echo "${rules_name} already up to date (v${VERSION})."
      fi
    elif grep -q "Code Red Workflow Trigger" "${rules_file}"; then
      backup_file "${rules_file}"
      python3 - "${rules_file}" "${trigger_block}" <<'PYEOF'
import pathlib, re, sys
p = pathlib.Path(sys.argv[1])
block = sys.argv[2].strip()
text = p.read_text(encoding="utf-8")
updated = re.sub(r"## Code Red Workflow Trigger.*?(?=\n## |\Z)", block, text, flags=re.DOTALL)
p.write_text(updated, encoding="utf-8")
PYEOF
      echo "Migrated legacy trigger block to v${VERSION} in ${rules_file}"
    else
      backup_file "${rules_file}"
      printf "\n%s\n" "${trigger_block}" >> "${rules_file}"
      echo "Appended code-red trigger block (v${VERSION}) to ${rules_file}"
    fi
  else
    mkdir -p "$(dirname "${rules_file}")"
    printf "%s\n\n%s\n" "${header}" "${trigger_block}" > "${rules_file}"
    echo "Created ${rules_file} with code-red trigger block (v${VERSION})"
  fi
}

if [[ "${UNINSTALL}" -eq 0 && ! -f "${SOURCE_SKILL}" ]]; then
  echo "Error: Source skill not found: ${SOURCE_SKILL}" >&2
  exit 1
fi

if [[ -z "${CONFIG_ROOT}" && -z "${HOME:-}" ]]; then
  echo "Error: HOME is not set. Pass --config-root explicitly." >&2
  exit 1
fi

if [[ "${PLATFORM}" == "all" ]]; then
  for p in antigravity claude codex; do
    install_for_platform "${p}" ""
  done
else
  install_for_platform "${PLATFORM}" "${CONFIG_ROOT}"
fi
