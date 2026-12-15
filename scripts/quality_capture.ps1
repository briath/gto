param(
    [Parameter(Position = 0)]
    [ValidateSet("quick", "api", "strict")]
    [string]$Mode = "quick",
    [string]$ApiBaseUrl = "http://127.0.0.1:8000",
    [switch]$DryRun,
    [switch]$RequireFixtures,
    [switch]$Help,
    [string]$ReportJson = "reports/capture_quality_gate.json",
    [string]$ReportMd = "reports/capture_quality_gate.md"
)

if ($Help) {
    Write-Host "Usage: .\scripts\quality_capture.ps1 [quick|api|strict] [-DryRun] [-RequireFixtures] [-ApiBaseUrl URL] [-ReportJson PATH] [-ReportMd PATH]"
    Write-Host "Modes: quick skips API, api allows warning API status, strict fails warnings."
    exit 0
}

$pythonCmd = Get-Command python -ErrorAction SilentlyContinue
if (-not $pythonCmd) {
    Write-Error "Python was not found in PATH. Install Python 3.10+ or activate the project environment."
    exit 2
}

$argsList = @(
    "scripts/run_capture_quality_gate.py",
    "--api-base-url", $ApiBaseUrl,
    "--report-json", $ReportJson,
    "--report-md", $ReportMd
)

if ($Mode -eq "quick") {
    $argsList += "--skip-api"
    $argsList += "--allow-warning"
}
elseif ($Mode -eq "api") {
    $argsList += "--allow-warning"
}
if ($DryRun) { $argsList += "--dry-run" }
if ($RequireFixtures) { $argsList += "--require-fixtures" }

Write-Host "Capture quality preset: $Mode"
Write-Host "  api_base_url: $ApiBaseUrl"
Write-Host "  dry_run: $DryRun"
Write-Host "  require_fixtures: $RequireFixtures"
Write-Host "  report_json: $ReportJson"
Write-Host "  report_md: $ReportMd"

python @argsList
if ($LASTEXITCODE -ne 0) {
    Write-Host "Capture quality preset '$Mode' failed with exit code $LASTEXITCODE. Check the report files above for details." -ForegroundColor Red
}
exit $LASTEXITCODE
