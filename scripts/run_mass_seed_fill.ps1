param(
    [string]$Config = "config\kb_seed\btn_vs_bb_flop_mass_1000.json",
    [int]$RunItems = 100,
    [int]$Chunks = 10,
    [string]$SolverKind = "texas_solver",
    [string]$LogPath = "reports\mass_seed_fill.log"
)

$ErrorActionPreference = "Stop"

$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $root

$logFullPath = Join-Path $root $LogPath
$logDir = Split-Path -Parent $logFullPath
if (-not (Test-Path -LiteralPath $logDir)) {
    New-Item -ItemType Directory -Path $logDir | Out-Null
}

$runner = (Resolve-Path "scripts\run_texas_solver_docker.ps1").Path
$resources = (Resolve-Path "vendor_bin\texas_solver\resources").Path

$env:REAL_SOLVER_ENABLED = "true"
$env:REAL_SOLVER_KIND = $SolverKind
$env:REAL_SOLVER_COMMAND = "powershell -ExecutionPolicy Bypass -File $runner"
$env:REAL_SOLVER_RESOURCE_DIR = $resources
$env:REAL_SOLVER_INPUT_MODE = "cli_args"
$env:REAL_SOLVER_TIMEOUT_SECONDS = "300"

function Write-LogLine {
    param([string]$Message)
    $line = "$(Get-Date -Format o) $Message"
    Add-Content -LiteralPath $logFullPath -Value $line -Encoding UTF8
}

function Invoke-LoggedPython {
    param([string[]]$Arguments)
    & python @Arguments 2>&1 | Out-File -LiteralPath $logFullPath -Append -Encoding UTF8
    return $LASTEXITCODE
}

Write-LogLine "mass seed fill started config=$Config run_items=$RunItems chunks=$Chunks solver_kind=$SolverKind"

$dockerExit = Invoke-LoggedPython @("scripts/check_docker_runtime.py", "--wait-seconds", "60")
if ($dockerExit -ne 0) {
    Write-LogLine "docker runtime check failed exit=$dockerExit"
    exit $dockerExit
}

$runtimeExit = Invoke-LoggedPython @("scripts/check_real_solver_runtime.py")
if ($runtimeExit -ne 0) {
    Write-LogLine "runtime check failed exit=$runtimeExit"
    exit $runtimeExit
}

$dbGuardExit = Invoke-LoggedPython @("scripts/kb_mass_fill_status.py", "--strict-db", "--allow-failures", "--config", $Config, "--json")
if ($dbGuardExit -ne 0) {
    Write-LogLine "mass fill database guard failed exit=$dbGuardExit"
    exit $dbGuardExit
}

for ($index = 1; $index -le $Chunks; $index++) {
    Write-LogLine "chunk $index/$Chunks started"
    $exitCode = Invoke-LoggedPython @(
        "scripts/seed_kb_mvp.py",
        "--config",
        $Config,
        "--mode",
        "run-build",
        "--solver-kind",
        $SolverKind,
        "--run-items",
        "$RunItems",
        "--strict-real",
        "--retry-failed"
    )
    Write-LogLine "chunk $index/$Chunks finished exit=$exitCode"

    Invoke-LoggedPython @("scripts/seed_kb_mvp.py", "--config", $Config, "--mode", "inventory") | Out-Null

    if ($exitCode -ne 0) {
        Write-LogLine "stopping after failed chunk $index"
        exit $exitCode
    }

    $statusJson = & python "scripts/kb_mass_fill_status.py" "--strict-db" "--allow-failures" "--config" $Config "--json" 2>&1 | Out-String
    $statusExit = $LASTEXITCODE
    $statusJson | Out-File -LiteralPath $logFullPath -Append -Encoding UTF8
    if ($statusExit -ne 0) {
        Write-LogLine "stopping after status check failure exit=$statusExit"
        exit $statusExit
    }
    $status = $statusJson | ConvertFrom-Json
    if ($status.totals.queued_count -eq 0 -and $status.totals.running_count -eq 0 -and $status.totals.failed_count -eq 0) {
        Write-LogLine "config completed after chunk $index; skipping remaining empty chunks"
        break
    }
}

Write-LogLine "mass seed fill finished"
