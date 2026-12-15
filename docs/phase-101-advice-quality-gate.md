# Phase 101: Advice Quality Gate

## Goal

Protect the phase 100 advice contract with repeatable smoke fixtures, a local quality gate, CI automation, and documentation.

## Implemented

- Added advice smoke fixtures in `apps/api/tests/fixtures/advice_smoke`.
- Added fixture runner `apps/api/tests/test_advice_smoke_fixtures.py`.
- Added fixture exporter `scripts/export_advice_fixture.py`.
- Added advice quality gate `scripts/run_advice_quality_gate.py`.
- Added PowerShell preset wrapper `scripts/quality_advice.ps1`.
- Added GitHub Actions workflow `.github/workflows/advice-quality-gate.yml`.
- Added UI smoke checklist in `docs/advice-ui-smoke-checklist.md`.
- Added usage documentation in `docs/advice-quality-gate.md`.
- Added script-level tests in `apps/api/tests/test_phase101_advice_quality_gate.py`.

## Current Fixture Coverage

- Exact library answer.
- Missing solution.
- Mock fallback.
- Queued solution.
- Unsupported preflop scope.

## Still Not Covered

- Similar-library smoke fixture with seeded nearby solution.
- Live API smoke for setup-dependent exact-library cases.
- Automatic frontend screenshot verification for the advice panel.
- Posting advice report summaries to pull requests.
