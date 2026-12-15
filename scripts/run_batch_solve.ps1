param(
    [Parameter(Mandatory=$true)]
    [int]$BatchId,
    [int]$MaxItems = 10,
    [switch]$RetryFailed,
    [switch]$StopOnError
)

$ErrorActionPreference = "Stop"
$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path

Push-Location $root
try {
    $body = @{
        max_items = $MaxItems
        retry_failed = [bool]$RetryFailed
        stop_on_error = [bool]$StopOnError
    } | ConvertTo-Json

    Invoke-RestMethod `
        -Uri "http://127.0.0.1:8000/batch-solve/$BatchId/run" `
        -Method Post `
        -ContentType "application/json" `
        -Body $body
}
finally {
    Pop-Location
}
