$ErrorActionPreference = "Stop"

$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$image = "pokerbot-texas-solver-builder"
$outDir = Join-Path $root "vendor_bin\texas_solver"
$sourceDir = Join-Path $root "third_party\solvers\TexasSolver-console"

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    throw "Docker is not installed or not available in PATH."
}

if (-not (Test-Path (Join-Path $sourceDir "CMakeLists.txt"))) {
    throw "TexasSolver-console source is missing. Expected: $sourceDir"
}

New-Item -ItemType Directory -Force -Path $outDir | Out-Null

docker build -f (Join-Path $root "docker\texas-solver\Dockerfile") -t $image $root
if ($LASTEXITCODE -ne 0) {
    throw "Docker build failed with exit code $LASTEXITCODE."
}

docker run --rm -v "${outDir}:/out" $image
if ($LASTEXITCODE -ne 0) {
    throw "Docker run failed with exit code $LASTEXITCODE."
}

$binary = Join-Path $outDir "console_solver"
$resources = Join-Path $outDir "resources"
$dockerRunner = Join-Path $root "scripts\run_texas_solver_docker.ps1"

Write-Host ""
Write-Host "TexasSolver build output:"
Write-Host "  Binary:   $binary"
Write-Host "  Resources: $resources"
Write-Host ""
Write-Host "Use these environment values:"
Write-Host "  REAL_SOLVER_ENABLED=true"
Write-Host "  REAL_SOLVER_KIND=texas_solver"
Write-Host "  REAL_SOLVER_COMMAND=powershell -ExecutionPolicy Bypass -File $dockerRunner"
Write-Host "  REAL_SOLVER_RESOURCE_DIR=$resources"
Write-Host "  REAL_SOLVER_INPUT_MODE=cli_args"
Write-Host ""
Write-Host "Linux binary exported for inspection:"
Write-Host "  $binary"
