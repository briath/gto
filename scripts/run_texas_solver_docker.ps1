param(
    [Alias("i")]
    [string]$InputFile,

    [Alias("r")]
    [string]$ResourceDir,

    [Alias("m")]
    [string]$Mode = "holdem",

    [switch]$Version
)

$ErrorActionPreference = "Stop"

if ($Version) {
    Write-Output "pokerbot TexasSolver Docker wrapper"
    exit 0
}

if (-not $InputFile) {
    throw "InputFile is required. Pass -i <commands.txt>."
}

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    throw "Docker is not installed or not available in PATH."
}

$inputPath = (Resolve-Path $InputFile).Path
$runDir = Split-Path -Parent $inputPath
$inputName = Split-Path -Leaf $inputPath

if (-not $ResourceDir) {
    $root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
    $ResourceDir = Join-Path $root "vendor_bin\texas_solver\resources"
}
$resolvedResources = (Resolve-Path $ResourceDir).Path

docker run --rm `
    -v "${runDir}:/work" `
    -v "${resolvedResources}:/resources:ro" `
    -w /work `
    pokerbot-texas-solver-builder `
    /src/TexasSolver-console/install/console_solver `
    -i "/work/$inputName" `
    -r "/resources" `
    -m $Mode

if ($LASTEXITCODE -ne 0) {
    throw "TexasSolver Docker runner failed with exit code $LASTEXITCODE."
}
