# Phase 104: Seeded Advice Cleanup

Goal: make seeded live advice smoke safe for repeated local and CI runs.

## What Was Added

- `POST /debug/advice-fixture-cleanup` for removing only seeded advice fixture solutions.
- Seed metadata on fixture-created solutions: `case_id`, `seed_run_id`, `cleanup_tag`, `created_by`, and `seeded_at`.
- `--cleanup-seeded-fixtures`, `--cleanup-mode`, and `--cleanup-tag` in `scripts/run_advice_quality_gate.py`.
- `-CleanupSeededFixtures`, `-CleanupMode`, and `-CleanupTag` in `scripts/quality_advice.ps1`.
- CI seeded live smoke now runs cleanup after seeding.
- Tests for disabled cleanup, delete, noop, repeated cleanup, safety refusal, and gate cleanup failures.

## Why It Matters

The advice gate can now test setup-dependent fixtures through a real running API without permanently polluting the local or CI database.

Cleanup is intentionally conservative. It checks fixture metadata before touching a solution record and skips anything that does not look like a seeded quality-gate artifact.

## Local Command

```powershell
$env:ENABLE_DEBUG_ADVICE_SEED = "true"
python scripts/run_advice_quality_gate.py --api-base-url http://127.0.0.1:8005 --seed-setup-fixtures --cleanup-seeded-fixtures --cleanup-mode delete_seeded
```

Use `--cleanup-mode noop` when you want to verify the cleanup path without deleting data.
