param(
    [int]$RunItems = 100,
    [int]$ChunksPerConfig = 10,
    [int]$MaxPasses = 1,
    [string]$SolverKind = "texas_solver",
    [string]$ManifestPath = "config\kb_seed\mass_fill_plan.json",
    [string]$LogPath = "reports\mass_seed_fill_plan.log",
    [string]$PidPath = "reports\kb_mass_fill.pid"
)

$ErrorActionPreference = "Stop"

$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $root

$pidFullPath = Join-Path $root $PidPath
if (Test-Path -LiteralPath $pidFullPath) {
    $existingPid = Get-Content -LiteralPath $pidFullPath -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($existingPid -and (Get-Process -Id $existingPid -ErrorAction SilentlyContinue)) {
        Write-Output "KB mass fill already runs pid=$existingPid log=$(Join-Path $root $LogPath)"
        exit 0
    }
}

& python "scripts\check_docker_runtime.py" "--wait-seconds" "60"
if ($LASTEXITCODE -ne 0) {
    throw "Docker runtime is not ready. Start Docker Desktop and retry."
}

& docker compose up -d postgres
if ($LASTEXITCODE -ne 0) {
    throw "Could not start persistent Postgres container."
}

Start-Sleep -Seconds 5
& python "scripts\check_kb_runtime_health.py" "--require-postgres" "--allow-failures" "--config" "config\kb_seed\btn_vs_bb_flop_mass_1000.json"
if ($LASTEXITCODE -ne 0) {
    throw "Knowledge-base runtime health check failed."
}

$plan = Join-Path $root "scripts\run_mass_seed_fill_plan.ps1"
$process = Start-Process -FilePath powershell -WindowStyle Hidden -WorkingDirectory $root -ArgumentList @(
    "-NoProfile",
    "-ExecutionPolicy",
    "Bypass",
    "-File",
    $plan,
    "-RunItems",
    "$RunItems",
    "-ChunksPerConfig",
    "$ChunksPerConfig",
    "-MaxPasses",
    "$MaxPasses",
    "-SolverKind",
    $SolverKind,
    "-ManifestPath",
    $ManifestPath,
    "-LogPath",
    $LogPath
) -PassThru

$pidDir = Split-Path -Parent $pidFullPath
if (-not (Test-Path -LiteralPath $pidDir)) {
    New-Item -ItemType Directory -Path $pidDir | Out-Null
}
Set-Content -LiteralPath $pidFullPath -Value $process.Id -Encoding ASCII

Write-Output "KB mass fill started pid=$($process.Id) log=$(Join-Path $root $LogPath)"
