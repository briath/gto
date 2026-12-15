param(
    [Parameter(Mandatory=$true)]
    [string]$BuildId,
    [string]$ApiBaseUrl = "http://127.0.0.1:8000",
    [int]$ChunkSize = 5,
    [int]$MaxChunks = 10,
    [switch]$RetryFailed,
    [switch]$StopOnWarning
)

$ErrorActionPreference = "Stop"

function Get-Readiness {
    param([string]$TargetBuildId)
    Invoke-RestMethod -Uri "$ApiBaseUrl/knowledge-base/builds/$TargetBuildId/readiness" -Method Get
}

function Invoke-Chunk {
    param([string]$TargetBuildId)
    $body = @{
        max_items = $ChunkSize
        retry_failed = [bool]$RetryFailed
        stop_on_error = $true
    } | ConvertTo-Json
    Invoke-RestMethod -Uri "$ApiBaseUrl/knowledge-base/builds/$TargetBuildId/run" -Method Post -ContentType "application/json" -Body $body
}

$history = @()
for ($index = 1; $index -le $MaxChunks; $index++) {
    $before = Get-Readiness -TargetBuildId $BuildId
    if (-not $before.can_continue) {
        $history += [PSCustomObject]@{
            chunk = $index
            action = "stop_before_run"
            recommendation = $before.recommendation
            solved = $before.solved_count
            failed = $before.failed_count
            remaining = $before.remaining_count
        }
        break
    }

    $null = Invoke-Chunk -TargetBuildId $BuildId
    $after = Get-Readiness -TargetBuildId $BuildId
    $history += [PSCustomObject]@{
        chunk = $index
        action = "ran"
        recommendation = $after.recommendation
        solved = $after.solved_count
        failed = $after.failed_count
        validated = $after.validated_count
        ev_backed = $after.ev_backed_count
        remaining = $after.remaining_count
        can_continue = $after.can_continue
        can_activate = $after.can_activate
    }

    $completed = [int]$after.completed_count
    $evBacked = [int]$after.ev_backed_count
    if ($after.failed_count -gt 0 -or $after.warning_count -gt 0 -or $evBacked -lt $completed) {
        break
    }
    if ($StopOnWarning -and $after.warnings.Count -gt 0) {
        break
    }
    if ($after.can_activate -or -not $after.can_continue) {
        break
    }
}

$history | ConvertTo-Json -Depth 4
