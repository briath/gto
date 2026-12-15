# Capture Quality Gate Quickstart

This gate checks whether realtime capture changes are still safe before they reach the advisor pipeline.

## Local presets

Use the preset wrapper for normal work:

```powershell
.\scripts\quality_capture.ps1 quick
```

Modes:

- `quick`: runs exported fixture tests only and skips API calls.
- `api`: runs fixture tests and checks the local API quality endpoints; warnings do not fail the command.
- `strict`: runs fixture tests and API checks; warnings fail the command.

Useful flags:

- `-DryRun`: prints the planned fixture command, API calls, and report paths without running checks.
- `-RequireFixtures`: fails when `apps/api/tests/fixtures/capture_regression` has no exported JSON cases.
- `-ReportJson` and `-ReportMd`: choose report output paths.

## Direct Python command

```powershell
python scripts/run_capture_quality_gate.py --skip-api --report-json reports/capture_gate.json --report-md reports/capture_gate.md
```

For a CI-style strict local check:

```powershell
python scripts/run_capture_quality_gate.py --require-fixtures --report-json reports/capture_gate.json --report-md reports/capture_gate.md
```

## When to use `--require-fixtures`

Use it after the project has at least one intentional exported regression corpus. Before that point, the gate can still pass with a skipped fixture run so early CI remains usable.

## Reading the report

The Markdown report includes fixture pytest counts, stdout tail, API quality checks, failed case rows, and the final recommendation. JSON reports contain the same fields for automation.
