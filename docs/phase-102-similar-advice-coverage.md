# Phase 102: Similar Advice Coverage

## Goal

Protect the `similar_library` path for `/decision/advice`. This path is important because the app may not have an exact solved spot yet, but can still provide a nearby study answer with clear warnings.

## Implemented

- Added `apps/api/tests/fixtures/advice_smoke/similar_solution.json`.
- Extended advice fixture runner so `setup_solution.situation` can seed a different spot than the request.
- Added checks for non-empty matched spot, matched solution, and similarity score fields.
- Updated advice quality gate reports with setup-dependent skip counts and case ids.
- Updated dry-run output to show API cases and setup-dependent skipped cases separately.
- Added `--setup-dependent` to `scripts/export_advice_fixture.py`.
- Added tests for setup-dependent API skip reporting and exporter behavior.
- Updated advice quality gate documentation.

## Why It Matters

Similar answers are useful, but dangerous if they look exact. This phase makes sure similar advice remains visibly approximate and cannot silently become "library exact" in the user contract.

## Still Not Covered

- Live API seeding for setup-dependent similar fixtures.
- Multiple similarity tiers.
- UI-specific visual regression for similar-answer warnings.
