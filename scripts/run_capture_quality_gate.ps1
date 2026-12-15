param(
    [string]$ApiBaseUrl = "http://127.0.0.1:8000",
    [switch]$SkipApi,
    [switch]$AllowWarning = $true,
    [switch]$DryRun,
    [switch]$RequireFixtures,
    [switch]$Help,
    [string]$ReportJson = "reports/capture_quality_gate.json",
    [string]$ReportMd = "reports/capture_quality_gate.md"
)

if ($Help) {
    Write-Host "Usage: .\scripts\run_capture_quality_gate.ps1 [-SkipApi] [-AllowWarning] [-DryRun] [-RequireFixtures] [-ApiBaseUrl URL] [-ReportJson PATH] [-ReportMd PATH]"
    exit 0
}

$pythonCmd = Get-Command python -ErrorAction SilentlyContinue
if (-not $pythonCmd) {
    Write-Error "Python was not found in PATH. Install Python 3.10+ or activate the project environment."
    exit 2
}

$argsList = @("scripts/run_capture_quality_gate.py", "--api-base-url", $ApiBaseUrl, "--report-json", $ReportJson, "--report-md", $ReportMd)
if ($SkipApi) { $argsList += "--skip-api" }
if ($AllowWarning) { $argsList += "--allow-warning" }
if ($DryRun) { $argsList += "--dry-run" }
if ($RequireFixtures) { $argsList += "--require-fixtures" }

Write-Host "Capture quality gate"
Write-Host "  api_base_url: $ApiBaseUrl"
Write-Host "  skip_api: $SkipApi"
Write-Host "  allow_warning: $AllowWarning"
Write-Host "  dry_run: $DryRun"
Write-Host "  require_fixtures: $RequireFixtures"
Write-Host "  report_json: $ReportJson"
Write-Host "  report_md: $ReportMd"

python @argsList
if ($LASTEXITCODE -ne 0) {
    Write-Host "Capture quality gate failed with exit code $LASTEXITCODE. Check the report files above for details." -ForegroundColor Red
}
exit $LASTEXITCODE
