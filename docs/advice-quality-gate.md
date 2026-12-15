# Advice Quality Gate

The advice quality gate protects the main product path: `POST /decision/advice`.

It is separate from the capture quality gate. Capture checks OCR/parser/realtime capture behavior. Advice checks whether a structured poker situation produces a stable recommendation contract.

## Local Commands

Quick fixture-only run:

```powershell
.\scripts\quality_advice.ps1 quick
```

Dry run:

```powershell
.\scripts\quality_advice.ps1 quick -DryRun
```

Fixture + live API smoke:

```powershell
.\scripts\quality_advice.ps1 api
```

Fixture + live API smoke with setup seeding:

```powershell
$env:ENABLE_DEBUG_ADVICE_SEED = "true"
$env:DEBUG_ADVICE_FIXTURE_TOKEN = "dev-token"
.\scripts\quality_advice.ps1 api -SeedSetupFixtures -ApiBaseUrl http://127.0.0.1:8005
```

Fixture + live API smoke with temporary seeded data cleanup:

```powershell
$env:ENABLE_DEBUG_ADVICE_SEED = "true"
$env:DEBUG_ADVICE_FIXTURE_TOKEN = "dev-token"
.\scripts\quality_advice.ps1 api -SeedSetupFixtures -CleanupSeededFixtures -CleanupMode delete_seeded -ApiBaseUrl http://127.0.0.1:8005
```

Strict mode:

```powershell
.\scripts\quality_advice.ps1 strict
```

## Python Gate

```powershell
python scripts/run_advice_quality_gate.py --skip-api --require-fixtures --report-json reports/advice_gate.json --report-md reports/advice_gate.md
```

## Adding A Fixture

Fixtures live in `apps/api/tests/fixtures/advice_smoke`.

Use the exporter when you already have a request JSON:

```powershell
python scripts/export_advice_fixture.py --case-id my_case --description "My advice case" --request-json request.json --expected-status fallback --expected-source mock_fallback --requires-best-action true
```

For exact-library cases, add `setup_solution` manually so the pytest runner can seed the test database before calling `/decision/advice`.

For setup-dependent cases, such as exact-library and similar-library fixtures, add `setup_solution` and set `api_smoke` to `false`. The pytest runner covers these cases by seeding the test database. Live API smoke skips them unless the running API database has already been prepared.

The exporter can mark a case as setup-dependent:

```powershell
python scripts/export_advice_fixture.py --case-id my_similar_case --description "Similar advice case" --request-json request.json --expected-status similar --expected-source similar_library --requires-best-action true --setup-dependent
```

## Fixture Expectations

Each fixture checks:

- HTTP 200 from `/decision/advice`.
- Expected `status` and `source`.
- Presence of `summary_ru`, `explanation_ru`, `warnings`, `next_steps`, and `advisor_response`.
- Whether `best_action` should exist.
- That fallback/similar/missing answers are not mislabeled as exact library GTO.

## Similar Fixtures

`similar_solution.json` seeds a solved spot that is close to, but not the same as, the request spot. It verifies:

- `status=similar`.
- `source=similar_library`.
- `matched_spot_id`, `matched_solution_id`, and `similarity_score` are present.
- The response clearly warns that the answer is not exact GTO.
- The Russian source label is not "Точное решение из базы".

Advice reports now show how many setup-dependent cases were skipped by live API smoke. Those cases are still covered by the fixture pytest runner.

## Seeded Live API Smoke

Setup-dependent fixtures can be checked over HTTP when the API is started with:

```powershell
$env:ENABLE_DEBUG_ADVICE_SEED = "true"
$env:DEBUG_ADVICE_FIXTURE_TOKEN = "dev-token"
python -m uvicorn app.main:app --app-dir apps/api --host 127.0.0.1 --port 8005
```

Then run:

```powershell
python scripts/run_advice_quality_gate.py --api-base-url http://127.0.0.1:8005 --seed-setup-fixtures --debug-token dev-token
```

This calls `POST /debug/advice-fixture-seed` before `POST /decision/advice` for fixtures that contain `setup_solution`.

To keep the live database clean after a seeded smoke run:

```powershell
python scripts/run_advice_quality_gate.py --api-base-url http://127.0.0.1:8005 --seed-setup-fixtures --cleanup-seeded-fixtures --cleanup-mode delete_seeded --debug-token dev-token
```

Cleanup uses the seed metadata written into the solution analysis. It refuses to delete records whose `cleanup_tag`, optional `seed_run_id`, `spot_id`, or `config_id` do not match the seeded fixture. Available cleanup modes:

- `delete_seeded`: delete only records created by the current seeded gate run.
- `archive_seeded`: mark seeded records as archived through a safe failed status marker.
- `noop`: validate the cleanup request path without changing data.

## Debug Token

If `DEBUG_ADVICE_FIXTURE_TOKEN` is set on the API process, seed and cleanup calls must include:

```http
X-Debug-Token: dev-token
```

The quality gate reads `DEBUG_ADVICE_FIXTURE_TOKEN` from the environment automatically, or you can pass `--debug-token`. Reports only include `debug_token_configured=true`; they do not write the token value.

## Debug Audit

Seed and cleanup calls write audit events to `advice_fixture_audit_events`. To include an audit summary in the gate report:

```powershell
python scripts/run_advice_quality_gate.py --api-base-url http://127.0.0.1:8005 --seed-setup-fixtures --cleanup-seeded-fixtures --fetch-debug-audit --debug-token dev-token
```

The audit endpoint is protected by the same env and token rules:

```http
GET /debug/advice-fixture-audit?seed_run_id=advice_gate_...
X-Debug-Token: dev-token
```

For a compact diagnostic view:

```powershell
Invoke-RestMethod `
  -Uri "http://127.0.0.1:8005/debug/advice-fixture-audit/summary?seed_run_id=advice_gate_xxx" `
  -Headers @{ "X-Debug-Token" = "dev-token" }
```

Reports include `audit_event_count`, `audit_summary`, a compact event summary, and audit warnings if lookup failed. The gate tries `/debug/advice-fixture-audit/summary` first and falls back to raw audit events if needed. Audit lookup warnings do not fail an otherwise healthy advice gate run.

## Local History

The gate can append compact run summaries to a local history file:

```powershell
python scripts/run_advice_quality_gate.py --skip-api --append-history --compare-history --history-json reports/advice_quality_gate_history.json
```

With the wrapper:

```powershell
.\scripts\quality_advice.ps1 api -SeedSetupFixtures -CleanupSeededFixtures -FetchDebugAudit -AppendHistory -CompareHistory
```

History entries include fixture counts, API counts, seed/cleanup counts, audit counts, and compact audit summary fields. They do not include debug tokens, full stdout, or full audit event payloads.

Use `--history-limit 50` or `-HistoryLimit 50` to keep only the latest runs. CI does not persist this history yet; local/dev history is intentionally opt-in.

## CI History

Manual GitHub Actions runs can persist advice gate history between runs. In `workflow_dispatch`, set:

- `use_history=true`
- `history_guard_mode=warn` or `fail`

The workflow tries to download the previous `advice-quality-history` artifact into:

```text
reports/advice_quality_gate_history.json
```

If no artifact exists, the download step is best-effort and the run continues as the first history entry. After seeded live smoke, the workflow uploads the updated history artifact for the next manual run.

Pull request runs do not use persistent history yet.

## History Guard

History comparison only reports deltas. History guard evaluates those deltas against a policy:

```powershell
python scripts/run_advice_quality_gate.py --skip-api --compare-history --history-guard --history-guard-mode warn
```

Start with `warn` mode. It records violations in reports without changing the exit code. Once the metrics are stable, use `--history-guard-mode fail` to fail the gate on regressions.

Useful guard options:

```powershell
--max-fixture-failed-delta 0
--max-api-failed-delta 0
--max-fixture-skipped-delta 0
--max-audit-failure-count 0
--max-cleanup-failure-count 0
--forbid-audit-status skipped
--forbid-audit-status overwrite_rejected
```

Wrapper example:

```powershell
.\scripts\quality_advice.ps1 api -CompareHistory -HistoryGuard -HistoryGuardMode warn -ForbidAuditStatus skipped,overwrite_rejected
```

Do not enable `ENABLE_DEBUG_ADVICE_SEED` in production. The endpoint is disabled by default and intended only for local development and CI smoke runs.
