# Phase 11: Solver Quality Checks

Phase 11 adds a quality-control layer for solver answers.

## Implemented

- `app.core.solver_quality` evaluates `DecisionAnalysis` results.
- Analysis metadata now includes:
  - `quality_status`
  - `quality_checks`
  - `quality_warnings`
- Added `POST /solver/debug/quality-check`.
- Added quality fixtures under `apps/api/tests/fixtures/solver/spots`.
- Added report generator:
  - `python -m app.solvers.quality_report`
  - `scripts/run_solver_quality.ps1`
- UI now shows a `Качество ответа` panel.

## Quality Statuses

- `validated`: all checks passed.
- `warning`: result is usable, but one or more diagnostics need attention.
- `failed`: result is structurally inconsistent.
- `unsupported`: spot is outside the currently checked solver scope.

## Checks

- Scope support.
- Action evaluations exist.
- Frequencies sum to about 100%.
- Frequencies are finite.
- EV is present when expected.
- EV values are finite.
- Recommended action matches best EV, or best frequency when EV is unavailable.
- EV magnitude is inside a broad sanity bound.
- High-frequency actions are close to best EV.
- Mixed actions above 5% frequency have reasonably close EV.

## Report Command

```powershell
.\scripts\run_solver_quality.ps1
```

This runs the configured real solver over fixture spots and writes:

```text
docs/reports/solver-quality-report.md
```

## Current Limits

These checks validate structure and broad consistency. They do not prove that the EV matches Pio/GTO+/Simple Postflop. External benchmark comparison remains a future phase.
