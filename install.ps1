[CmdletBinding()]
param(
    [switch]$DryRun,
    [switch]$Uninstall,
    [string]$ConfigRoot = "",
    [ValidateSet("antigravity", "claude", "codex", "all")]
    [string]$Platform = "antigravity"
)

$ErrorActionPreference = "Stop"
$Version = "1.1.0"
$BeginMarker = "<!-- code-red:begin v$Version -->"
$EndMarker = "<!-- code-red:end v$Version -->"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$SourceSkill = Join-Path $ScriptDir ".agents\skills\code-red\SKILL.md"
$Utf8NoBom = New-Object System.Text.UTF8Encoding($false)

function Write-Utf8File([string]$Path, [string]$Content) {
    [System.IO.File]::WriteAllText($Path, $Content, $Utf8NoBom)
}

function Backup-File([string]$Path) {
    $Stamp = Get-Date -Format "yyyyMMdd-HHmmss"
    $BackupPath = "$Path.bak-$Stamp"
    Copy-Item -LiteralPath $Path -Destination $BackupPath -Force
    Write-Output "Backed up $Path -> $BackupPath"
}

function Get-PlatformSpec([string]$Name, [string]$CustomRoot) {
    if ([string]::IsNullOrWhiteSpace($env:USERPROFILE) -and [string]::IsNullOrWhiteSpace($CustomRoot)) {
        throw "USERPROFILE is not set. Pass -ConfigRoot explicitly."
    }
    switch ($Name) {
        "antigravity" {
            $Root = if ([string]::IsNullOrWhiteSpace($CustomRoot)) { Join-Path $env:USERPROFILE ".gemini\config" } else { $CustomRoot }
            return @{ Name = "antigravity"; Root = $Root; RulesFile = "GEMINI.md"; Header = "# Global Antigravity Rules"; DisplayPath = "~/.gemini/config/skills/code-red/SKILL.md" }
        }
        "claude" {
            $Root = if ([string]::IsNullOrWhiteSpace($CustomRoot)) { Join-Path $env:USERPROFILE ".claude" } else { $CustomRoot }
            return @{ Name = "claude"; Root = $Root; RulesFile = "CLAUDE.md"; Header = "# Global Claude Code Rules"; DisplayPath = "~/.claude/skills/code-red/SKILL.md" }
        }
        "codex" {
            $Root = if ([string]::IsNullOrWhiteSpace($CustomRoot)) { Join-Path $env:USERPROFILE ".codex" } else { $CustomRoot }
            return @{ Name = "codex"; Root = $Root; RulesFile = "AGENTS.md"; Header = "# Global Codex Rules"; DisplayPath = "~/.codex/skills/code-red/SKILL.md" }
        }
    }
}

function Build-TriggerBlock([string]$SkillDisplayPath) {
    return @"
$BeginMarker
## Code Red Workflow Trigger

- **Exact Start-of-Message Triggers:**
  - ``code red`` (or ``code red <path>`` / ``/code-red``): For simple security issues — activate ``code-red`` (``$SkillDisplayPath``) in **``standard`` (3-agent)** mode.
  - ``code red ultra`` (or ``code red ultra <path>`` / ``/code-red-ultra``): For important or mission-critical projects — activate ``code-red`` in **``defense-grade`` (9-agent)** mode.
  - Match case-insensitively at the start of the message (check ``code red ultra`` before ``code red``).
- **No Mid-Sentence Triggering:** Do **NOT** trigger the workflow when ``code red`` appears mid-sentence or in normal conversation (for example: ``"the server is in code red status"`` must NOT trigger it).
- **Target Default:** If no ``<path>`` argument is provided, default to the current workspace root.
- **Mandatory First Action:** Upon triggering, immediately print the target path, detected stack, and execution plan, and **wait for explicit user confirmation** per Section B (Preconditions) before creating a branch or making any edits.
$EndMarker
"@
}

function Invoke-PlatformInstall($Spec) {
    $SkillTargetDir = Join-Path $Spec.Root "skills\code-red"
    $SkillTarget = Join-Path $SkillTargetDir "SKILL.md"
    $RulesTarget = Join-Path $Spec.Root $Spec.RulesFile
    $TriggerBlock = Build-TriggerBlock $Spec.DisplayPath

    if ($Uninstall) {
        if (Test-Path -LiteralPath $SkillTargetDir) {
            if ($DryRun) {
                Write-Output "[DRY-RUN] Would remove $SkillTargetDir"
            } else {
                Remove-Item -LiteralPath $SkillTargetDir -Recurse -Force
                Write-Output "Removed $SkillTargetDir"
            }
        } else {
            Write-Output "Skill directory not found: $SkillTargetDir"
        }

        if (Test-Path -LiteralPath $RulesTarget) {
            $Existing = [System.IO.File]::ReadAllText($RulesTarget, $Utf8NoBom)
            $Updated = [regex]::Replace($Existing, "(?s)\r?\n?<!-- code-red:begin v[^>]+ -->.*?<!-- code-red:end v[^>]+ -->\r?\n?", "`n")
            if ($Updated -ne $Existing) {
                if ($DryRun) {
                    Write-Output "[DRY-RUN] Would remove code-red trigger block from $RulesTarget"
                } else {
                    Backup-File $RulesTarget
                    $Trimmed = $Updated.Trim()
                    if ([string]::IsNullOrWhiteSpace($Trimmed) -or $Trimmed -eq $Spec.Header) {
                        Remove-Item -LiteralPath $RulesTarget -Force
                        Write-Output "Removed empty $RulesTarget"
                    } else {
                        Write-Utf8File $RulesTarget ($Trimmed + "`n")
                        Write-Output "Removed code-red trigger block from $RulesTarget"
                    }
                }
            } else {
                Write-Output "No code-red trigger block found in $RulesTarget"
            }
        }
        return
    }

    if ($DryRun) {
        Write-Output "[DRY-RUN] ($($Spec.Name)) Would ensure directory $SkillTargetDir"
        Write-Output "[DRY-RUN] ($($Spec.Name)) Would copy $SourceSkill -> $SkillTarget"
        if (Test-Path -LiteralPath $RulesTarget) {
            Write-Output "[DRY-RUN] ($($Spec.Name)) Would backup and update $RulesTarget with $BeginMarker"
        } else {
            Write-Output "[DRY-RUN] ($($Spec.Name)) Would create $RulesTarget with $BeginMarker"
        }
        return
    }

    New-Item -ItemType Directory -Force -Path $SkillTargetDir | Out-Null
    if (Test-Path -LiteralPath $SkillTarget) {
        $SrcHash = (Get-FileHash -LiteralPath $SourceSkill -Algorithm SHA256).Hash
        $DstHash = (Get-FileHash -LiteralPath $SkillTarget -Algorithm SHA256).Hash
        if ($SrcHash -ne $DstHash) {
            Backup-File $SkillTarget
        }
    }
    Copy-Item -LiteralPath $SourceSkill -Destination $SkillTarget -Force
    Write-Output "Installed global code-red skill ($($Spec.Name)) to $SkillTarget"

    if (Test-Path -LiteralPath $RulesTarget) {
        $Existing = [System.IO.File]::ReadAllText($RulesTarget, $Utf8NoBom)
        $MarkerPattern = "(?s)<!-- code-red:begin v[^>]+ -->.*?<!-- code-red:end v[^>]+ -->"
        if ([regex]::IsMatch($Existing, $MarkerPattern)) {
            $NewContent = [regex]::Replace($Existing, $MarkerPattern, $TriggerBlock.Trim())
            if ($NewContent -ne $Existing) {
                Backup-File $RulesTarget
                Write-Utf8File $RulesTarget $NewContent
                Write-Output "Updated code-red trigger block (v$Version) in $RulesTarget"
            } else {
                Write-Output "$($Spec.RulesFile) already up to date (v$Version)."
            }
        } elseif ($Existing -match "Code Red Workflow Trigger") {
            Backup-File $RulesTarget
            $LegacyPattern = "(?s)## Code Red Workflow Trigger.*?(?=\r?\n## |\z)"
            $NewContent = [regex]::Replace($Existing, $LegacyPattern, $TriggerBlock.Trim())
            Write-Utf8File $RulesTarget $NewContent
            Write-Output "Migrated legacy trigger block to v$Version in $RulesTarget"
        } else {
            Backup-File $RulesTarget
            $Separator = if ($Existing.EndsWith("`n")) { "`n" } else { "`n`n" }
            Write-Utf8File $RulesTarget ($Existing + $Separator + $TriggerBlock.Trim() + "`n")
            Write-Output "Appended code-red trigger block (v$Version) to $RulesTarget"
        }
    } else {
        New-Item -ItemType Directory -Force -Path (Split-Path -Parent $RulesTarget) | Out-Null
        Write-Utf8File $RulesTarget ($Spec.Header + "`n`n" + $TriggerBlock.Trim() + "`n")
        Write-Output "Created $RulesTarget with code-red trigger block (v$Version)"
    }
}

if (-not $Uninstall -and -not (Test-Path -LiteralPath $SourceSkill)) {
    throw "Source skill not found: $SourceSkill"
}

$Platforms = if ($Platform -eq "all") { @("antigravity", "claude", "codex") } else { @($Platform) }
if ($Platform -eq "all" -and -not [string]::IsNullOrWhiteSpace($ConfigRoot)) {
    throw "-ConfigRoot cannot be combined with -Platform all."
}

foreach ($P in $Platforms) {
    $Spec = Get-PlatformSpec $P $ConfigRoot
    Invoke-PlatformInstall $Spec
}
