# Windows + Linux installers
# Run: powershell -ExecutionPolicy Bypass -File installer\build.ps1

param(
    [switch]$SkipClean,
    [switch]$WindowsOnly,
    [switch]$LinuxOnly
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

$Args = @("installer\build_all.py")
if ($SkipClean) { $Args += "--skip-clean" }
if ($WindowsOnly) { $Args += "--windows-only" }
if ($LinuxOnly) { $Args += "--linux-only" }

python @Args
