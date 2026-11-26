<#
.SYNOPSIS
    Installs or uninstalls the Abiotic Factor Turkish localization .pak mod.

.DESCRIPTION
    Copies dist\AbioticFactorTurkish_P.pak into
    <GameDir>\AbioticFactor\Content\Paks\~mods\, or removes it when -Uninstall is specified.
    Supports -WhatIf and -Confirm via ShouldProcess.

.PARAMETER GameDir
    Path to the Abiotic Factor Steam installation directory.
    Defaults to "C:\Program Files (x86)\Steam\steamapps\common\AbioticFactor".

.PARAMETER PakPath
    Path to the built .pak file. Defaults to <repo>\dist\AbioticFactorTurkish_P.pak.

.PARAMETER Uninstall
    Removes the installed mod .pak from AbioticFactor\Content\Paks\~mods\.
#>
[CmdletBinding(SupportsShouldProcess = $true)]
param(
    [Parameter()]
    [string]$GameDir = "C:\Program Files (x86)\Steam\steamapps\common\AbioticFactor",

    [Parameter()]
    [string]$PakPath = "",

    [Parameter()]
    [switch]$Uninstall
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $PSScriptRoot
if ([string]::IsNullOrWhiteSpace($PakPath)) {
    $PakPath = Join-Path $RepoRoot "dist\AbioticFactorTurkish_P.pak"
}

if (-not (Test-Path -LiteralPath $GameDir -PathType Container)) {
    throw "Game directory not found: $GameDir"
}

$PaksDir = Join-Path $GameDir "AbioticFactor\Content\Paks"
if (-not (Test-Path -LiteralPath $PaksDir -PathType Container)) {
    throw "Expected Unreal Engine Paks directory not found: $PaksDir"
}

$RunningGame = Get-Process -Name "AbioticFactor-Win64-Shipping" -ErrorAction SilentlyContinue
if ($RunningGame) {
    Write-Warning "Abiotic Factor appears to be running. Close the game before loading or removing .pak mods."
}

$ModsDir = Join-Path $PaksDir "~mods"
$PakFileName = Split-Path -Leaf $PakPath
$TargetPak = Join-Path $ModsDir $PakFileName

if ($Uninstall) {
    if (Test-Path -LiteralPath $TargetPak -PathType Leaf) {
        if ($PSCmdlet.ShouldProcess($TargetPak, "Remove Turkish localization mod")) {
            Remove-Item -LiteralPath $TargetPak -Force
            Write-Host "Uninstalled: $TargetPak"
        }
    }
    else {
        Write-Host "Mod is not installed at: $TargetPak"
    }
    return
}

if (-not (Test-Path -LiteralPath $PakPath -PathType Leaf)) {
    throw "Built .pak file not found: $PakPath. Run scripts\pack_mod.py (or scripts\build_poc.py) first."
}

if (-not (Test-Path -LiteralPath $ModsDir -PathType Container)) {
    if ($PSCmdlet.ShouldProcess($ModsDir, "Create ~mods directory")) {
        New-Item -ItemType Directory -Path $ModsDir -Force | Out-Null
    }
}

if ($PSCmdlet.ShouldProcess($TargetPak, "Copy $PakPath")) {
    Copy-Item -LiteralPath $PakPath -Destination $TargetPak -Force
    $InstalledInfo = Get-Item -LiteralPath $TargetPak
    Write-Host "Installed Turkish localization mod ($($InstalledInfo.Length) bytes):"
    Write-Host "  Source: $PakPath"
    Write-Host "  Target: $TargetPak"
}
