$ErrorActionPreference = "Stop"

$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$runner = (Resolve-Path (Join-Path $root "scripts\run_texas_solver_docker.ps1")).Path
$resources = (Resolve-Path (Join-Path $root "vendor_bin\texas_solver\resources")).Path

$env:PYTHONPATH = "apps/api"
$env:REAL_SOLVER_ENABLED = "true"
$env:REAL_SOLVER_KIND = "texas_solver"
$env:REAL_SOLVER_COMMAND = "powershell -ExecutionPolicy Bypass -File $runner"
$env:REAL_SOLVER_RESOURCE_DIR = $resources
$env:REAL_SOLVER_INPUT_MODE = "cli_args"
$env:REAL_SOLVER_TIMEOUT_SECONDS = "300"

Push-Location $root
try {
    python -m app.solvers.quality_report
}
finally {
    Pop-Location
}
