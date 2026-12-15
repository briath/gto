# Phase 103: Advice Live Seed Mode

## Goal

Let live API smoke validate setup-dependent advice fixtures, including exact-library and similar-library cases, by seeding temporary solved spots through a debug-only endpoint.

## Implemented

- Added `POST /debug/advice-fixture-seed`.
- Added `AdviceFixtureSeedRequest` and `AdviceFixtureSeedResponse`.
- Protected the seed endpoint with `ENABLE_DEBUG_ADVICE_SEED=true`.
- Added `--seed-setup-fixtures` to `scripts/run_advice_quality_gate.py`.
- Advice gate now reports seed enabled, seeded count, and seed failures.
- Added `-SeedSetupFixtures` to `scripts/quality_advice.ps1`.
- Added workflow-dispatch seeded live smoke step to `.github/workflows/advice-quality-gate.yml`.
- Added endpoint tests for disabled, exact-library, and similar-library seed flows.
- Added gate unit tests for seed success and seed failure.

## Safety

The debug seed endpoint writes spot/config/solution records. It is disabled by default and must only be enabled for local development or isolated CI smoke runs.

## Still Not Covered

- Automatic cleanup of seeded live API records after smoke.
- Authentication for debug endpoints.
- Seeded live smoke on every pull request.
