#!/usr/bin/env pwsh
$ErrorActionPreference = 'Stop'

$SrcDir = $PSScriptRoot
$AgentsDir = Join-Path $HOME '.agents\skills'
if ($env:CLAUDE_CONFIG_DIR) {
    $ClaudeDir = Join-Path $env:CLAUDE_CONFIG_DIR 'skills'
} else {
    $ClaudeDir = Join-Path $HOME '.claude\skills'
}
$GeminiDir = Join-Path $HOME '.gemini\antigravity-cli\skills'

function Make-Link {
    param([string]$Src, [string]$Dst)
    $existing = Get-Item -LiteralPath $Dst -Force -ErrorAction SilentlyContinue
    if ($null -ne $existing) {
        if ($existing.LinkType -notin @('Junction', 'SymbolicLink')) {
            throw "Refusing to replace non-link destination: $Dst"
        }
        Remove-Item -LiteralPath $Dst -Force
    }
    New-Item -ItemType Junction -Path $Dst -Target $Src | Out-Null
    Write-Host "linked: $Dst -> $Src"
}

New-Item -ItemType Directory -Force -Path $AgentsDir | Out-Null
New-Item -ItemType Directory -Force -Path $ClaudeDir | Out-Null
New-Item -ItemType Directory -Force -Path $GeminiDir | Out-Null

Get-ChildItem -LiteralPath $SrcDir -Directory | ForEach-Object {
    if (-not (Test-Path -LiteralPath (Join-Path $_.FullName 'SKILL.md') -PathType Leaf)) { return }
    $name = $_.Name
    $src = $_.FullName
    Make-Link -Src $src -Dst (Join-Path $AgentsDir $name)
    Make-Link -Src $src -Dst (Join-Path $ClaudeDir $name)
    Make-Link -Src $src -Dst (Join-Path $GeminiDir $name)
}
