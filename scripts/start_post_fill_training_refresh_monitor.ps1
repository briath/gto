param(
    [int]$PollSeconds = 300,
    [string]$PidPath = "reports\post_fill_training_refresh.pid",
    [string]$LogPath = "reports\post_fill_training_refresh.log"
)

$ErrorActionPreference = "Stop"

$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $root

$pidFullPath = Join-Path $root $PidPath
if (Test-Path -LiteralPath $pidFullPath) {
    $existingPid = Get-Content -LiteralPath $pidFullPath -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($existingPid -and (Get-Process -Id $existingPid -ErrorAction SilentlyContinue)) {
        Write-Output "Post-fill training monitor already runs pid=$existingPid"
        exit 0
    }
}

$monitor = Join-Path $root "scripts\wait_and_run_post_fill_training_refresh.ps1"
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
Write-Output "Post-fill training monitor started pid=$($process.Id) log=$(Join-Path $root $LogPath)"
