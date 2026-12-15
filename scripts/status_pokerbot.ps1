param(
    [string]$ApiUrl = "http://127.0.0.1:8000",
    [string]$ApiPidPath = "reports\decision_api.pid",
    [string]$FillPidPath = "reports\kb_mass_fill.pid",
    [string]$ContinuationPidPath = "reports\kb_fill_continuation.pid",
    [string]$TrainingMonitorPidPath = "reports\post_fill_training_refresh.pid",
    [string]$ColabInboxMonitorPidPath = "reports\colab_result_inbox.pid",
    [string]$FillLogPath = "reports\mass_seed_fill_plan.log",
    [int]$TailLines = 12
)

$ErrorActionPreference = "Stop"

$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $root

function Read-ProcessStatus {
    param([string]$Label, [string]$Path)

    $fullPath = Join-Path $root $Path
    if (-not (Test-Path -LiteralPath $fullPath)) {
        Write-Output "$Label pid_file=missing"
        return
    }

    $processId = Get-Content -LiteralPath $fullPath -ErrorAction Stop | Select-Object -First 1
    if (-not $processId) {
        Write-Output "$Label pid_file=empty"
        return
    }
    $process = Get-Process -Id $processId -ErrorAction SilentlyContinue
    if ($process) {
        Write-Output "$Label pid=$processId running=true started=$($process.StartTime.ToString('s'))"
    } else {
        Write-Output "$Label pid=$processId running=false"
    }
}

Write-Output "PokerBOT Runtime Status"
Read-ProcessStatus -Label "decision_api" -Path $ApiPidPath
Read-ProcessStatus -Label "kb_mass_fill" -Path $FillPidPath
Read-ProcessStatus -Label "kb_fill_continuation" -Path $ContinuationPidPath
Read-ProcessStatus -Label "post_fill_training_refresh" -Path $TrainingMonitorPidPath
Read-ProcessStatus -Label "colab_result_inbox" -Path $ColabInboxMonitorPidPath

try {
    $apiHealth = Invoke-RestMethod -Method Get -Uri "$ApiUrl/health" -TimeoutSec 5
    Write-Output "api url=$ApiUrl reachable=true status=$($apiHealth.status)"
} catch {
    Write-Output "api url=$ApiUrl reachable=false error=$($_.Exception.Message)"
}

try {
    $kbHealth = Invoke-RestMethod -Method Get -Uri "$ApiUrl/knowledge-base/runtime-health" -TimeoutSec 60
    $counts = $kbHealth.counts
    $totals = $kbHealth.fill.totals
    Write-Output "kb status=$($kbHealth.status) postgres=$($kbHealth.database.persistent_postgres) reachable=$($kbHealth.database.reachable)"
    Write-Output "solutions total=$($counts.solutions) real_ev=$($counts.real_ev_solutions) validated=$($counts.validated_solutions) warning=$($counts.warning_solutions)"
    Write-Output "fill done=$($totals.done_count)/$($totals.planned_count) queued=$($totals.queued_count) running=$($totals.running_count) failed=$($totals.failed_count)"
} catch {
    Write-Output "kb reachable=false error=$($_.Exception.Message)"
}

Write-Output "remote_bundles:"
& python "scripts\audit_remote_solver_bundles.py"
if ($LASTEXITCODE -ne 0) {
    Write-Output "remote_bundles_attention_required=true"
}

Write-Output "training_snapshot:"
& python "scripts\status_training_snapshot.py"
if ($LASTEXITCODE -ne 0) {
    Write-Output "training_snapshot_attention_required=true"
}

Write-Output "colab_performance:"
& python "scripts\report_colab_performance.py" "--hours" "2" "--workers" "2" "--utilization" "0.85"
if ($LASTEXITCODE -ne 0) {
    Write-Output "colab_performance_attention_required=true"
}

$fillLogFullPath = Join-Path $root $FillLogPath
if (Test-Path -LiteralPath $fillLogFullPath) {
    Write-Output "fill_log=$fillLogFullPath"
    Get-Content -LiteralPath $fillLogFullPath -Tail $TailLines
} else {
    Write-Output "fill_log=missing"
}
