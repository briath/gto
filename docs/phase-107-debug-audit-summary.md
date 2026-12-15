# Phase 107: Debug Audit Summary

Goal: make seeded advice smoke audit data easier to read.

## What Was Added

- `GET /debug/advice-fixture-audit/summary`.
- Summary response with action counts, status counts, success/failure counts, case ids, seed run ids, latest event timestamp, and events.
- Quality gate audit fetch now tries the summary endpoint first.
- Raw audit endpoint fallback remains available for compatibility.
- Markdown reports now include an `Audit Summary` section.
- Tests for summary auth, aggregation, filters, quality gate summary fetch, fallback, and markdown output.

## Local Lookup

```powershell
Invoke-RestMethod `
  -Uri "http://127.0.0.1:8005/debug/advice-fixture-audit/summary?seed_run_id=advice_gate_xxx" `
  -Headers @{ "X-Debug-Token" = "dev-token" }
```

The endpoint uses the same debug env and token protection as seed, cleanup, and raw audit endpoints.
