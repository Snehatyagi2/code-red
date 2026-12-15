$ErrorActionPreference = "Stop"

$ConfigRoot = Join-Path $env:USERPROFILE ".gemini\config"
$SkillTargetDir = Join-Path $ConfigRoot "skills\code-red"
$RulesTarget = Join-Path $ConfigRoot "GEMINI.md"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path

New-Item -ItemType Directory -Force -Path $SkillTargetDir | Out-Null
Copy-Item -Force (Join-Path $ScriptDir ".agents\skills\code-red\SKILL.md") (Join-Path $SkillTargetDir "SKILL.md")

$TriggerRule = @"

## Code Red Workflow Trigger

- **Exact Start-of-Message Trigger:** When a user message begins with the exact phrase ``code red`` (case-insensitive), optionally followed by a target path (``code red <path>``), or invokes ``/code-red``, immediately activate and follow the global ``code-red`` skill (``~/.gemini/config/skills/code-red/SKILL.md``).
- **No Mid-Sentence Triggering:** Do **NOT** trigger the workflow when ``code red`` appears mid-sentence or in normal conversation (for example: ``"the server is in code red status"`` must NOT trigger it).
- **Target Default:** If no ``<path>`` argument is provided, default to the current workspace root.
- **Mandatory First Action:** Upon triggering, immediately print the target path, detected stack, and execution plan, and **wait for explicit user confirmation** per Section B (Preconditions) before creating a branch or making any edits.
"@

if (Test-Path $RulesTarget) {
    $Existing = Get-Content $RulesTarget -Raw
    if ($Existing -notmatch "Code Red Workflow Trigger") {
        $Stamp = Get-Date -Format "yyyyMMdd-HHmmss"
        Copy-Item $RulesTarget "$RulesTarget.bak-$Stamp"
        Add-Content -Path $RulesTarget -Value $TriggerRule
        Write-Output "Backed up existing GEMINI.md and appended Code Red trigger rule."
    } else {
        Write-Output "GEMINI.md already contains Code Red Workflow Trigger."
    }
} else {
    Set-Content -Path $RulesTarget -Value ("# Global Antigravity Rules`r`n" + $TriggerRule.TrimStart())
    Write-Output "Created $RulesTarget"
}

Write-Output "Installed global code-red skill to $SkillTargetDir\SKILL.md"
