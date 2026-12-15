param(
    [Parameter(Position = 0)]
    [ValidateSet("quick", "api", "strict")]
    [string]$Mode = "quick",
    [string]$ApiBaseUrl = "http://127.0.0.1:8000",
    [switch]$DryRun,
    [switch]$RequireFixtures,
    [switch]$SeedSetupFixtures,
    [switch]$CleanupSeededFixtures,
    [ValidateSet("delete_seeded", "archive_seeded", "noop")]
    [string]$CleanupMode = "delete_seeded",
    [string]$CleanupTag = "advice_quality_gate",
    [string]$DebugToken = $env:DEBUG_ADVICE_FIXTURE_TOKEN,
    [switch]$FetchDebugAudit,
    [switch]$AppendHistory,
    [switch]$CompareHistory,
    [string]$HistoryJson = "reports/advice_quality_gate_history.json",
    [int]$HistoryLimit = 50,
    [switch]$HistoryGuard,
    [ValidateSet("warn", "fail")]
    [string]$HistoryGuardMode = "warn",
    [int]$MaxFixtureFailedDelta = 0,
    [int]$MaxApiFailedDelta = 0,
    [int]$MaxFixtureSkippedDelta = 0,
    [int]$MaxAuditFailureCount = 0,
    [int]$MaxCleanupFailureCount = 0,
    [string[]]$ForbidAuditStatus = @(),
    [switch]$Help,
    [string]$ReportJson = "reports/advice_quality_gate.json",
    [string]$ReportMd = "reports/advice_quality_gate.md"
)

if ($Help) {
    Write-Host "Usage: .\scripts\quality_advice.ps1 [quick|api|strict] [-DryRun] [-RequireFixtures] [-SeedSetupFixtures] [-CleanupSeededFixtures] [-CleanupMode delete_seeded|archive_seeded|noop] [-CleanupTag TAG] [-DebugToken TOKEN] [-FetchDebugAudit] [-AppendHistory] [-CompareHistory] [-HistoryGuard] [-HistoryGuardMode warn|fail] [-HistoryJson PATH] [-HistoryLimit N] [-ApiBaseUrl URL] [-ReportJson PATH] [-ReportMd PATH]"
    Write-Host "Modes: quick skips live API smoke, api runs fixtures + live API smoke, strict requires fixtures + live API smoke."
    exit 0
}

$pythonCmd = Get-Command python -ErrorAction SilentlyContinue
if (-not $pythonCmd) {
    Write-Error "Python was not found in PATH. Install Python 3.10+ or activate the project environment."
    exit 2
}

$argsList = @(
    "scripts/run_advice_quality_gate.py",
    "--api-base-url", $ApiBaseUrl,
    "--report-json", $ReportJson,
    "--report-md", $ReportMd
)

if ($Mode -eq "quick") {
    $argsList += "--skip-api"
}
if ($Mode -eq "strict") {
    $argsList += "--require-fixtures"
}
if ($RequireFixtures) { $argsList += "--require-fixtures" }
if ($DryRun) { $argsList += "--dry-run" }
if ($SeedSetupFixtures) { $argsList += "--seed-setup-fixtures" }
if ($CleanupSeededFixtures) { $argsList += "--cleanup-seeded-fixtures" }
$argsList += "--cleanup-mode"
$argsList += $CleanupMode
$argsList += "--cleanup-tag"
$argsList += $CleanupTag
if ($DebugToken) {
    $argsList += "--debug-token"
    $argsList += $DebugToken
}
if ($FetchDebugAudit) { $argsList += "--fetch-debug-audit" }
if ($AppendHistory) { $argsList += "--append-history" }
if ($CompareHistory) { $argsList += "--compare-history" }
$argsList += "--history-json"
$argsList += $HistoryJson
$argsList += "--history-limit"
$argsList += "$HistoryLimit"
if ($HistoryGuard) { $argsList += "--history-guard" }
$argsList += "--history-guard-mode"
$argsList += $HistoryGuardMode
$argsList += "--max-fixture-failed-delta"
$argsList += "$MaxFixtureFailedDelta"
$argsList += "--max-api-failed-delta"
$argsList += "$MaxApiFailedDelta"
$argsList += "--max-fixture-skipped-delta"
$argsList += "$MaxFixtureSkippedDelta"
$argsList += "--max-audit-failure-count"
$argsList += "$MaxAuditFailureCount"
$argsList += "--max-cleanup-failure-count"
$argsList += "$MaxCleanupFailureCount"
foreach ($status in $ForbidAuditStatus) {
    $argsList += "--forbid-audit-status"
    $argsList += $status
}

Write-Host "Advice quality preset: $Mode"
Write-Host "  api_base_url: $ApiBaseUrl"
Write-Host "  dry_run: $DryRun"
Write-Host "  require_fixtures: $($RequireFixtures -or $Mode -eq 'strict')"
Write-Host "  seed_setup_fixtures: $SeedSetupFixtures"
Write-Host "  cleanup_seeded_fixtures: $CleanupSeededFixtures"
Write-Host "  cleanup_mode: $CleanupMode"
Write-Host "  cleanup_tag: $CleanupTag"
Write-Host "  debug_token_configured: $([bool]$DebugToken)"
Write-Host "  fetch_debug_audit: $FetchDebugAudit"
Write-Host "  append_history: $AppendHistory"
Write-Host "  compare_history: $CompareHistory"
Write-Host "  history_json: $HistoryJson"
Write-Host "  history_limit: $HistoryLimit"
Write-Host "  history_guard: $HistoryGuard"
Write-Host "  history_guard_mode: $HistoryGuardMode"
Write-Host "  forbid_audit_status: $($ForbidAuditStatus -join ',')"
Write-Host "  report_json: $ReportJson"
Write-Host "  report_md: $ReportMd"

python @argsList
if ($LASTEXITCODE -ne 0) {
    Write-Host "Advice quality preset '$Mode' failed with exit code $LASTEXITCODE. Check the report files above for details." -ForegroundColor Red
}
exit $LASTEXITCODE
