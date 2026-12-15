param(
    [Parameter(Mandatory=$true)]
    [string]$BuildId,
    [string]$ApiBaseUrl = "http://127.0.0.1:8000",
    [int]$MaxItems = 5,
    [switch]$RetryFailed,
    [switch]$StopOnError
)

$ErrorActionPreference = "Stop"

$body = @{
    max_items = $MaxItems
    retry_failed = [bool]$RetryFailed
    stop_on_error = [bool]$StopOnError
} | ConvertTo-Json

$build = Invoke-RestMethod -Uri "$ApiBaseUrl/knowledge-base/builds/$BuildId/run" -Method Post -ContentType "application/json" -Body $body

[PSCustomObject]@{
    build_id = $build.build.build_id
    status = $build.build.status
    scope_id = $build.build.scope_id
    config_id = $build.build.config_id
    pack_id = $build.build.pack_id
    batch_id = $build.build.batch_id
    planned_count = $build.build.planned_count
    solved_count = $build.build.solved_count
    failed_count = $build.build.failed_count
    solved_percent = $build.coverage.solved_percent
    quality_status_distribution = ($build.coverage.quality_status_distribution | ConvertTo-Json -Compress)
    solver_kind_distribution = ($build.coverage.solver_kind_distribution | ConvertTo-Json -Compress)
    solver_source_distribution = ($build.coverage.solver_source_distribution | ConvertTo-Json -Compress)
}
