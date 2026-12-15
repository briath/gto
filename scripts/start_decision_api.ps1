param(
    [string]$HostAddress = "127.0.0.1",
    [int]$Port = 8000,
    [string]$LogPath = "reports\decision_api.log",
    [string]$PidPath = "reports\decision_api.pid"
)

$ErrorActionPreference = "Stop"

$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $root

& python "scripts\check_kb_runtime_health.py" "--require-postgres" "--allow-failures" "--config" "config\kb_seed\btn_vs_bb_flop_mass_1000.json"
if ($LASTEXITCODE -ne 0) {
    throw "Knowledge-base runtime is not ready."
}

$existing = Get-NetTCPConnection -LocalAddress $HostAddress -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
if ($existing) {
    Write-Output "Decision API already listens at http://$HostAddress`:$Port"
    exit 0
}

$logFullPath = Join-Path $root $LogPath
$logDir = Split-Path -Parent $logFullPath
if (-not (Test-Path -LiteralPath $logDir)) {
    New-Item -ItemType Directory -Path $logDir | Out-Null
}

$stderrLogPath = "$logFullPath.stderr"
$process = Start-Process -FilePath python -WindowStyle Hidden -WorkingDirectory $root -ArgumentList @(
    "-m",
    "uvicorn",
    "app.main:app",
    "--app-dir",
    "apps/api",
    "--host",
    $HostAddress,
    "--port",
    "$Port"
) -RedirectStandardOutput $logFullPath -RedirectStandardError $stderrLogPath -PassThru

for ($attempt = 1; $attempt -le 10; $attempt++) {
    Start-Sleep -Seconds 2
    try {
        $health = Invoke-RestMethod -Method Get -Uri "http://$HostAddress`:$Port/health" -TimeoutSec 3
        break
    } catch {
        if ($attempt -eq 10) {
            throw "Decision API did not become healthy within 20 seconds. Check $logFullPath"
        }
    }
}

$pidFullPath = Join-Path $root $PidPath
$pidDir = Split-Path -Parent $pidFullPath
if (-not (Test-Path -LiteralPath $pidDir)) {
    New-Item -ItemType Directory -Path $pidDir | Out-Null
}
Set-Content -LiteralPath $pidFullPath -Value $process.Id -Encoding ASCII

Write-Output "Decision API started pid=$($process.Id) url=http://$HostAddress`:$Port status=$($health.status) log=$logFullPath"
