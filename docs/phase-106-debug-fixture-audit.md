# Phase 106: Debug Fixture Audit

Goal: make debug advice fixture seed and cleanup operations observable.

## What Was Added

- `advice_fixture_audit_events` database table.
- Audit writes for seed results: `seeded`, `already_exists`, and `overwrite_rejected`.
- Audit writes for cleanup results: `deleted`, `archived`, `noop`, `skipped`, and `not_found`.
- Protected `GET /debug/advice-fixture-audit` endpoint.
- `--fetch-debug-audit` in `scripts/run_advice_quality_gate.py`.
- `-FetchDebugAudit` in `scripts/quality_advice.ps1`.
- CI seeded live smoke fetches audit events for its `seed_run_id`.
- Tests for audit writes, filters, token protection, report summaries, and lookup warnings.

## Audit Fields

Each event records action, case id, seed run id, cleanup tag, spot id, config id, solution id, result status, success flag, reason, cleanup mode, overwrite flag, token-configured flag, request IP, user agent, and timestamp.

The debug token value is never stored in audit rows or reports.

## Local Example

```powershell
$env:ENABLE_DEBUG_ADVICE_SEED = "true"
$env:DEBUG_ADVICE_FIXTURE_TOKEN = "dev-token"
python scripts/run_advice_quality_gate.py --api-base-url http://127.0.0.1:8005 --seed-setup-fixtures --cleanup-seeded-fixtures --fetch-debug-audit
```

Manual audit lookup:

```http
GET /debug/advice-fixture-audit?seed_run_id=advice_gate_123&limit=50
X-Debug-Token: dev-token
```

Audit lookup warnings do not fail the advice gate if the advice smoke itself passed.
