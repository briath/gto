param(
    [Parameter(Mandatory = $true)]
    [string]$DriveDir,
    [int]$PollSeconds = 120,
    [string]$PidPath = "reports\colab_drive_result_sync.pid",
    [string]$LogPath = "reports\colab_drive_result_sync.log"
)

$ErrorActionPreference = "Stop"

$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $root
$pidFullPath = Join-Path $root $PidPath
if (Test-Path -LiteralPath $pidFullPath) {
    $existingPid = Get-Content -LiteralPath $pidFullPath -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($existingPid -and (Get-Process -Id $existingPid -ErrorAction SilentlyContinue)) {
        Write-Output "Colab Drive result sync already runs pid=$existingPid"
        exit 0
    }
}

$watcher = Join-Path $root "scripts\watch_colab_drive_results.ps1"
$process = Start-Process -FilePath powershell -WindowStyle Hidden -WorkingDirectory $root -ArgumentList @(
    "-NoProfile",
    "-ExecutionPolicy",
    "Bypass",
    "-File",
    $watcher,
    "-DriveDir",
    $DriveDir,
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
Write-Output "Colab Drive result sync started pid=$($process.Id) log=$(Join-Path $root $LogPath)"
