param(
    [int]$PollSeconds = 60,
    [string]$PidPath = "reports\kb_fill_continuation.pid",
    [string]$LogPath = "reports\kb_fill_continuation.log"
)

$ErrorActionPreference = "Stop"

$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $root

$pidFullPath = Join-Path $root $PidPath
if (Test-Path -LiteralPath $pidFullPath) {
    $existingPid = Get-Content -LiteralPath $pidFullPath -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($existingPid -and (Get-Process -Id $existingPid -ErrorAction SilentlyContinue)) {
        Write-Output "KB fill continuation already runs pid=$existingPid"
        exit 0
    }
}

$monitor = Join-Path $root "scripts\wait_and_restart_kb_mass_fill.ps1"
$process = Start-Process -FilePath powershell -WindowStyle Hidden -WorkingDirectory $root -ArgumentList @(
    "-NoProfile",
    "-ExecutionPolicy",
    "Bypass",
    "-File",
    $monitor,
    "-PollSeconds",
    "$PollSeconds",
    "-LogPath",
    $LogPath
) -PassThru

$pidDir = Split-Path -Parent $pidFullPath
if (-not (Test-Path -LiteralPath $pidDir)) {
    New-Item -ItemType Directory -Path $pidDir | Out-Null
}
Set-Content -LiteralPath $pidFullPath -Value $process.Id -Encoding ASCII
Write-Output "KB fill continuation started pid=$($process.Id) log=$(Join-Path $root $LogPath)"
