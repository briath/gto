param(
    [int]$PollSeconds = 60,
    [string]$FillPidPath = "reports\kb_mass_fill.pid",
    [string]$LogPath = "reports\kb_fill_continuation.log"
)

$ErrorActionPreference = "Stop"

$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $root

$logFullPath = Join-Path $root $LogPath
$logDir = Split-Path -Parent $logFullPath
if (-not (Test-Path -LiteralPath $logDir)) {
    New-Item -ItemType Directory -Path $logDir | Out-Null
}

function Write-ContinuationLog {
    param([string]$Message)
    Add-Content -LiteralPath $logFullPath -Value "$(Get-Date -Format o) $Message" -Encoding UTF8
}

$fillPidFullPath = Join-Path $root $FillPidPath
$fillPid = Get-Content -LiteralPath $fillPidFullPath -ErrorAction SilentlyContinue | Select-Object -First 1
Write-ContinuationLog "continuation monitor started current_fill_pid=$fillPid"

while ($fillPid -and (Get-Process -Id $fillPid -ErrorAction SilentlyContinue)) {
    Start-Sleep -Seconds $PollSeconds
}

Write-ContinuationLog "previous fill stopped; starting manifest continuation"
& powershell -NoProfile -ExecutionPolicy Bypass -File "scripts\start_kb_mass_fill.ps1"
$exitCode = $LASTEXITCODE
Write-ContinuationLog "manifest continuation launcher finished exit=$exitCode"
exit $exitCode
