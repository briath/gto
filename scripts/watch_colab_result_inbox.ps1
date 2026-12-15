param(
    [int]$PollSeconds = 120,
    [string]$LogPath = "reports\colab_result_inbox.log"
)

$ErrorActionPreference = "Stop"

$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $root

$logFullPath = Join-Path $root $LogPath
$logDir = Split-Path -Parent $logFullPath
if (-not (Test-Path -LiteralPath $logDir)) {
    New-Item -ItemType Directory -Path $logDir | Out-Null
}

function Write-InboxLog {
    param([string]$Message)
    Add-Content -LiteralPath $logFullPath -Value "$(Get-Date -Format o) $Message" -Encoding UTF8
}

Write-InboxLog "Colab result inbox monitor started poll_seconds=$PollSeconds"
while ($true) {
    $reclaimOutput = & python "scripts\reclaim_expired_remote_solver_bundles.py" 2>&1
    $reclaimExitCode = $LASTEXITCODE
    try {
        $reclaimPayload = ($reclaimOutput -join "`n") | ConvertFrom-Json
        if ($reclaimPayload.reclaimed_bundle_count -gt 0) {
            Write-InboxLog "reclaim bundles=$($reclaimPayload.reclaimed_bundle_count) released_tasks=$($reclaimPayload.released_task_count)"
        }
    } catch {
        Write-InboxLog "reclaim output could not be parsed exit=$reclaimExitCode"
        $reclaimOutput | Add-Content -LiteralPath $logFullPath -Encoding UTF8
    }
    $output = & python "scripts\ingest_colab_result_inbox.py" 2>&1
    $exitCode = $LASTEXITCODE
    try {
        $payload = ($output -join "`n") | ConvertFrom-Json
        if ($payload.ingested_file_count -gt 0 -or $payload.rejected_file_count -gt 0) {
            Write-InboxLog "scan files=$($payload.file_count) ingested=$($payload.ingested_file_count) archived=$($payload.already_archived_file_count) rejected=$($payload.rejected_file_count)"
        }
    } catch {
        Write-InboxLog "scan output could not be parsed exit=$exitCode"
        $output | Add-Content -LiteralPath $logFullPath -Encoding UTF8
    }
    Start-Sleep -Seconds $PollSeconds
}
