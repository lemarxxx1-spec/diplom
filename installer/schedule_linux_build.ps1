# Schedule Linux .run build after reboot (runs once).
$ErrorActionPreference = "Stop"
$Script = Join-Path $PSScriptRoot "build_linux_wsl.ps1"
$Startup = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\Startup"
$Launcher = Join-Path $Startup "SIRS-Logic-Linux-Build.bat"

@"
@echo off
powershell.exe -ExecutionPolicy Bypass -WindowStyle Normal -File "$Script"
"@ | Set-Content -Path $Launcher -Encoding ASCII

Write-Host "Startup launcher: $Launcher"
Write-Host "Linux .run build will start after you log in (10-30 min)."
Write-Host "Reboot in 60 seconds..."
shutdown /r /t 60 /c "Reboot for WSL - Linux installer build will run after login"
