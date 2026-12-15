param(
    [int]$BatchId = 0,
    [int]$MaxItems = 100,
    [double]$PollInterval = 5,
    [switch]$Once,
    [switch]$RetryFailed,
    [switch]$StopOnError
)

$ErrorActionPreference = "Stop"
$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path

Push-Location $root
try {
    $env:PYTHONPATH = "apps/api"
    $argsList = @(
        "-m", "app.workers.batch_worker",
        "--max-items", "$MaxItems",
        "--poll-interval", "$PollInterval"
    )
    if ($BatchId -gt 0) {
        $argsList += @("--batch-id", "$BatchId")
    }
    if ($Once) {
        $argsList += "--once"
    }
    if ($RetryFailed) {
        $argsList += "--retry-failed"
    }
    if ($StopOnError) {
        $argsList += "--stop-on-error"
    }
    python @argsList
}
finally {
    Pop-Location
}
