# Phase 109: History Regression Guard

Goal: turn advice gate history comparison into an optional regression guard.

## What Was Added

- `--history-guard` flag for policy evaluation.
- `--history-guard-mode warn|fail`.
- Delta limits for fixture/API failures and skipped fixtures.
- Absolute limits for audit failures and cleanup failures.
- Forbidden audit statuses via repeated `--forbid-audit-status`.
- `History Guard` section in Markdown reports.
- PowerShell wrapper flags for guard policy.
- Compact guard result in history entries.
- Tests for policy defaults, violations, warn/fail modes, and Markdown output.

## Recommended Start

Use warning mode first:

```powershell
.\scripts\quality_advice.ps1 api -CompareHistory -HistoryGuard -HistoryGuardMode warn
```

After the metric behavior is stable, switch selected local or CI jobs to:

```powershell
.\scripts\quality_advice.ps1 api -CompareHistory -HistoryGuard -HistoryGuardMode fail
```

History guard is opt-in. Normal gate runs keep their existing behavior.
