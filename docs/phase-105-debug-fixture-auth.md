# Phase 105: Debug Fixture Auth

Goal: protect seeded advice debug endpoints with an optional token layer while keeping local development usable.

## What Was Added

- Shared debug access check for advice fixture seed and cleanup endpoints.
- Optional `DEBUG_ADVICE_FIXTURE_TOKEN` support.
- Required `X-Debug-Token` header when the token env var is configured.
- `--debug-token` in `scripts/run_advice_quality_gate.py`.
- `-DebugToken` in `scripts/quality_advice.ps1`.
- Advice quality reports expose only `debug_token_configured`, never the token value.
- CI seeded live smoke now sets a debug token and exercises the protected path.
- Tests for disabled endpoints, missing token, wrong token, valid token, gate headers, and token masking.

## Runtime Rules

- `ENABLE_DEBUG_ADVICE_SEED` disabled: seed and cleanup return `404`.
- `ENABLE_DEBUG_ADVICE_SEED` enabled and `DEBUG_ADVICE_FIXTURE_TOKEN` empty: local/dev compatibility mode.
- `ENABLE_DEBUG_ADVICE_SEED` enabled and `DEBUG_ADVICE_FIXTURE_TOKEN` set: requests must include `X-Debug-Token`.

## Local Example

```powershell
$env:ENABLE_DEBUG_ADVICE_SEED = "true"
$env:DEBUG_ADVICE_FIXTURE_TOKEN = "dev-token"
python -m uvicorn app.main:app --app-dir apps/api --host 127.0.0.1 --port 8005
python scripts/run_advice_quality_gate.py --api-base-url http://127.0.0.1:8005 --seed-setup-fixtures --cleanup-seeded-fixtures --debug-token dev-token
```

Do not enable these debug endpoints in production.
