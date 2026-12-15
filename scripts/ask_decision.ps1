param(
    [Parameter(Mandatory = $true)]
    [string]$Path,
    [string]$ApiBaseUrl = "http://127.0.0.1:8000"
)

$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$OutputEncoding = [Console]::OutputEncoding

$fullPath = (Resolve-Path -LiteralPath $Path).Path
$body = Get-Content -LiteralPath $fullPath -Raw -Encoding UTF8
$client = New-Object System.Net.WebClient
$client.Headers["Content-Type"] = "application/json; charset=utf-8"
$responseBytes = $client.UploadData(
    "$ApiBaseUrl/decision/from-json/compact",
    "POST",
    [System.Text.Encoding]::UTF8.GetBytes($body)
)
[System.Text.Encoding]::UTF8.GetString($responseBytes)
