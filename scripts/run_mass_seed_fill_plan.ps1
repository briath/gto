param(
    [string]$ManifestPath = "config\kb_seed\mass_fill_plan.json",
    [string[]]$Configs = @(),
    [int]$RunItems = 100,
    [int]$ChunksPerConfig = 10,
    [int]$MaxPasses = 1,
    [string]$SolverKind = "texas_solver",
    [string]$LogPath = "reports\mass_seed_fill_plan.log"
)

$ErrorActionPreference = "Stop"

$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $root

if ($Configs.Count -eq 0) {
    $manifestFullPath = Join-Path $root $ManifestPath
    if (-not (Test-Path -LiteralPath $manifestFullPath)) {
        throw "Mass-fill manifest not found: $manifestFullPath"
    }
    $manifest = Get-Content -LiteralPath $manifestFullPath -Raw | ConvertFrom-Json
    $Configs = @($manifest.configs | ForEach-Object { [string]$_ })
}
if ($Configs.Count -eq 0) {
    throw "Mass-fill plan has no configs."
}

$logFullPath = Join-Path $root $LogPath
$logDir = Split-Path -Parent $logFullPath
if (-not (Test-Path -LiteralPath $logDir)) {
    New-Item -ItemType Directory -Path $logDir | Out-Null
}

function Write-PlanLog {
    param([string]$Message)
    Add-Content -LiteralPath $logFullPath -Value "$(Get-Date -Format o) $Message" -Encoding UTF8
}

Write-PlanLog "mass fill plan started configs=$($Configs -join ',') run_items=$RunItems chunks_per_config=$ChunksPerConfig max_passes=$MaxPasses"

for ($pass = 1; $pass -le $MaxPasses; $pass++) {
    Write-PlanLog "plan pass $pass/$MaxPasses started"
    foreach ($config in $Configs) {
        Write-PlanLog "config started $config"
        & powershell -NoProfile -ExecutionPolicy Bypass -File "scripts\run_mass_seed_fill.ps1" `
            -Config $config `
            -RunItems $RunItems `
            -Chunks $ChunksPerConfig `
            -SolverKind $SolverKind `
            -LogPath $LogPath
        $exitCode = $LASTEXITCODE
        Write-PlanLog "config finished $config exit=$exitCode"
        if ($exitCode -ne 0) {
            Write-PlanLog "plan stopped after failed config $config"
            exit $exitCode
        }
    }
}

Write-PlanLog "mass fill plan finished"
