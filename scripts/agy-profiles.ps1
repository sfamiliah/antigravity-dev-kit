# Perfiles de enrutado de modelos y helpers para Antigravity CLI (agy) — Windows PowerShell.
# Cargar en $PROFILE:
#   . "C:\ruta\al\repo\scripts\agy-profiles.ps1"

$script:AgyKitDir = Split-Path -Parent $PSScriptRoot

function agy-fast   { agy --model gemini-helium-low @args }
function agy-mech   { agy --model gemini-helium-medium @args }
function agy-dev    { agy --model gemini-4-neon-medium @args }
function agy-deep   { agy --model gemini-4-neon-high @args }
function agy-arch   { agy --model gemini-4-carbon-high @args }
function agy-orch   { agy --model gemini-pro-orchestrator-neon @args }
function agy-claude { agy --model claude-sonnet-5-5-medium @args }
function agy-opus   { agy --model claude-opus-5-5-high @args }

function agy-doctor {
    python (Join-Path $script:AgyKitDir "scripts\kit-doctor.py") @args
}

function agy-stats {
    python (Join-Path $script:AgyKitDir "scripts\kit-metrics.py") @args
}

function agy-study {
    python (Join-Path $script:AgyKitDir "plugins\core-dev-skills\skills\tutor-mode\scripts\study_srs.py") @args
}

function agy-devmode {
    param([ValidateSet("on", "off", "status")][string]$Action = "status")
    $root = (git rev-parse --show-toplevel 2>$null)
    if (-not $root) { $root = (Get-Location).Path }
    $marker = Join-Path $root ".agy-dev-mode"
    switch ($Action) {
        "on" {
            New-Item -ItemType File -Path $marker -Force | Out-Null
            $exclude = (git -C $root rev-parse --git-path info/exclude 2>$null)
            if ($exclude) {
                $excludePath = if ([System.IO.Path]::IsPathRooted($exclude)) { $exclude } else { Join-Path $root $exclude }
                $dir = Split-Path -Parent $excludePath
                if (-not (Test-Path $dir)) { New-Item -ItemType Directory -Path $dir -Force | Out-Null }
                $lines = if (Test-Path $excludePath) { Get-Content $excludePath } else { @() }
                if ($lines -notcontains ".agy-dev-mode") { Add-Content -Path $excludePath -Value ".agy-dev-mode" }
            }
            Write-Output "dev-flow-gate ACTIVO en $marker"
        }
        "off" {
            Remove-Item -Path $marker -Force -ErrorAction SilentlyContinue
            Write-Output "dev-flow-gate DESACTIVADO en $root"
        }
        "status" {
            if (Test-Path $marker) { Write-Output "dev-flow-gate: ACTIVO ($marker)" }
            else { Write-Output "dev-flow-gate: inactivo ($root)" }
        }
    }
}

function agy-mcp {
    param(
        [string]$Target = "status",
        [ValidateSet("on", "off", "status")][string]$Action = "status"
    )
    if ($Target -eq "status") {
        agy plugin list | Select-String -Pattern '^- (c7-docs|cbm-graph) '
        return
    }
    $plugin = switch ($Target) {
        { $_ -in @("c7", "c7-docs") } { "c7-docs" }
        { $_ -in @("cbm", "cbm-graph") } { "cbm-graph" }
        default { Write-Error "Uso: agy-mcp [c7|cbm] [on|off|status] | agy-mcp status"; return }
    }
    switch ($Action) {
        "on" { agy plugin enable $plugin; Write-Output "MCP $plugin: ENABLED (recuerda apagarlo al terminar)" }
        "off" { agy plugin disable $plugin; Write-Output "MCP $plugin: disabled" }
        "status" { agy plugin list | Select-String -Pattern "^- $plugin " }
    }
}
