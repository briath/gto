param(
    [int]$PollSeconds = 300,
    [string]$LogPath = "reports\post_fill_training_refresh.log"
)

$ErrorActionPreference = "Stop"

$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $root

$logFullPath = Join-Path $root $LogPath
$logDir = Split-Path -Parent $logFullPath
if (-not (Test-Path -LiteralPath $logDir)) {
    New-Item -ItemType Directory -Path $logDir | Out-Null
}

function Write-RefreshLog {
    param([string]$Message)
    Add-Content -LiteralPath $logFullPath -Value "$(Get-Date -Format o) $Message" -Encoding UTF8
}

Write-RefreshLog "post-fill training monitor started poll_seconds=$PollSeconds"
while ($true) {
    & python "scripts\run_post_fill_training_refresh.py" *> "$logFullPath.latest"
    $exitCode = $LASTEXITCODE
    if ($exitCode -eq 0) {
        Write-RefreshLog "post-fill training refresh completed"
        Get-Content -LiteralPath "$logFullPath.latest" | Add-Content -LiteralPath $logFullPath -Encoding UTF8
        exit 0
    }
    if ($exitCode -ne 2) {
        Write-RefreshLog "post-fill training refresh failed exit=$exitCode"
        Get-Content -LiteralPath "$logFullPath.latest" | Add-Content -LiteralPath $logFullPath -Encoding UTF8
        exit $exitCode
    }
    Write-RefreshLog "exact fill incomplete; waiting"
    Start-Sleep -Seconds $PollSeconds
}
