param(
    [Parameter(Mandatory=$true)]
    [string]$BuildId,

    [string]$ApiBaseUrl = "http://127.0.0.1:8000",

    [int]$MaxItemsPerChunk = 5,

    [int]$MaxChunks = 10,

    [switch]$RetryFailed,

    [switch]$StopOnError
)

$ErrorActionPreference = "Stop"

function Get-Readiness {
    param([string]$Id)
    Invoke-RestMethod -Uri "$ApiBaseUrl/knowledge-base/builds/$Id/readiness" -Method Get
}

function Run-Chunk {
    param([string]$Id)
    $body = @{
        max_items = $MaxItemsPerChunk
        retry_failed = [bool]$RetryFailed
        stop_on_error = [bool]$StopOnError
    } | ConvertTo-Json
    Invoke-RestMethod -Uri "$ApiBaseUrl/knowledge-base/builds/$Id/run" -Method Post -ContentType "application/json" -Body $body
}

function Write-Readiness {
    param($Readiness, [int]$Chunk)
    [PSCustomObject]@{
        chunk = $Chunk
        build_id = $Readiness.build_id
        recommendation = $Readiness.recommendation
        next_action = $Readiness.next_action
        can_continue = $Readiness.can_continue
        can_activate = $Readiness.can_activate
        planned = $Readiness.planned_count
        solved = $Readiness.solved_count
        skipped = $Readiness.skipped_count
        remaining = $Readiness.remaining_count
        failed = $Readiness.failed_count
        validated = $Readiness.validated_count
        ev_backed = $Readiness.ev_backed_count
        unknown = $Readiness.unknown_count
        warnings = $Readiness.warning_count
        blocking = ($Readiness.blocking_reasons -join ",")
        message = $Readiness.message
    } | Format-List
}

$readiness = Get-Readiness -Id $BuildId
Write-Readiness -Readiness $readiness -Chunk 0

for ($chunk = 1; $chunk -le $MaxChunks; $chunk++) {
    if (-not $readiness.can_continue) {
        break
    }
    Run-Chunk -Id $BuildId | Out-Null
    $readiness = Get-Readiness -Id $BuildId
    Write-Readiness -Readiness $readiness -Chunk $chunk
    if ($readiness.recommendation -in @("pause_and_debug", "archive_candidate", "ready_for_activation")) {
        break
    }
}

if ($readiness.recommendation -eq "ready_for_activation") {
    Write-Host "Candidate is ready for activation."
} elseif ($readiness.recommendation -eq "pause_and_debug") {
    Write-Host "Paused for debug."
} elseif ($readiness.can_continue) {
    Write-Host "Stopped after MaxChunks; candidate can continue."
} else {
    Write-Host "Stopped. Recommendation: $($readiness.recommendation)"
}
