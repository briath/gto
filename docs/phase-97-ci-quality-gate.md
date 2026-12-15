# Phase 97 - CI Quality Gate

Goal: provide a single local/CI entrypoint for capture regression quality.

Commands:

```powershell
python scripts/run_capture_quality_gate.py --skip-api
python scripts/run_capture_quality_gate.py --api-base-url http://127.0.0.1:8000 --allow-warning
.\scripts\run_capture_quality_gate.ps1 -SkipApi
```

Reports:

```powershell
python scripts/run_capture_quality_gate.py --skip-api --report-json reports/capture_gate.json --report-md reports/capture_gate.md
```

Exit codes:

- `0`: quality gate passed, or warning was allowed.
- `1`: fixture tests or API gate failed.
- `2`: script/runtime/API error.

What it checks:

- Runs `apps/api/tests/test_capture_regression_fixtures.py`.
- Optionally reads API inventory, quality gate, and failure summary.
- Writes JSON and Markdown reports.

Use it before changing parser, OCR, card recognition, or capture session logic.
