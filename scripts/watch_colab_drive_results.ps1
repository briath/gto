param(
    [Parameter(Mandatory = $true)]
    [string]$DriveDir,
    [int]$PollSeconds = 120,
    [string]$LogPath = "reports\colab_drive_result_sync.log"
)

$ErrorActionPreference = "Stop"

$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $root
$logFullPath = Join-Path $root $LogPath
$logDir = Split-Path -Parent $logFullPath
if (-not (Test-Path -LiteralPath $logDir)) {
    New-Item -ItemType Directory -Path $logDir | Out-Null
}

function Write-SyncLog {
    param([string]$Message)
    Add-Content -LiteralPath $logFullPath -Value "$(Get-Date -Format o) $Message" -Encoding UTF8
}

Write-SyncLog "Colab Drive result sync started drive_dir=$DriveDir poll_seconds=$PollSeconds"
while ($true) {
    $output = & python "scripts\sync_colab_drive_results.py" --drive-dir $DriveDir 2>&1
    $exitCode = $LASTEXITCODE
    try {
        $payload = ($output -join "`n") | ConvertFrom-Json
        if ($payload.copied_file_count -gt 0 -or $payload.conflict_file_count -gt 0) {
            Write-SyncLog "scan copied=$($payload.copied_file_count) unchanged=$($payload.unchanged_file_count) conflicts=$($payload.conflict_file_count)"
        }
    } catch {
        Write-SyncLog "scan output could not be parsed exit=$exitCode"
        $output | Add-Content -LiteralPath $logFullPath -Encoding UTF8
    }
    Start-Sleep -Seconds $PollSeconds
}
