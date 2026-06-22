# Build Linux .run via WSL Debian.
$ErrorActionPreference = "Continue"
$Root = Split-Path -Parent $PSScriptRoot
$Log = Join-Path $Root "dist\installer\linux-wsl-build.log"
$Marker = Join-Path $Root "dist\installer\.linux-run-built"

function Write-Log($msg) {
    $line = "[$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')] $msg"
    Write-Host $line
    New-Item -ItemType Directory -Force -Path (Split-Path $Log) | Out-Null
    Add-Content -Path $Log -Value $line
}

if (Test-Path $Marker) {
    Write-Log "Already built, skip."
    exit 0
}

Write-Log "Waiting for WSL..."
$ready = $false
for ($i = 0; $i -lt 60; $i++) {
    wsl -d Debian echo ok 2>$null | Out-Null
    if ($LASTEXITCODE -eq 0) { $ready = $true; break }
    Start-Sleep -Seconds 5
}

if (-not $ready) {
    Write-Log "WSL Debian not available."
    exit 1
}

Write-Log "WSL ready. Building Linux .run (10-30 min)..."

$drive = $PSScriptRoot[0].ToString().ToLower()
$WslScript = "/mnt/$drive" + ($PSScriptRoot.Substring(2) -replace '\\', '/') + "/linux/wsl_build.sh"

wsl -d Debian -- bash -lc "sed -i 's/\r$//' '$WslScript' && bash '$WslScript'" *>&1 | ForEach-Object { Write-Log $_ }
if ($LASTEXITCODE -ne 0) {
    Write-Log "WSL build exit code: $LASTEXITCODE"
}

$pattern = Join-Path $Root "dist\installer\SIRS-Logic-Setup-*-linux-amd64.run"
$Run = Get-ChildItem $pattern -ErrorAction SilentlyContinue | Select-Object -First 1
if ($Run) {
    $mb = [math]::Round($Run.Length / 1MB, 1)
    Write-Log "Done: $($Run.FullName) ($mb MB)"
    New-Item -ItemType File -Path $Marker -Force | Out-Null
    $bat = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\Startup\SIRS-Logic-Linux-Build.bat"
    Remove-Item $bat -ErrorAction SilentlyContinue
    exit 0
}

Write-Log "Error: .run not found. See $Log"
exit 1
