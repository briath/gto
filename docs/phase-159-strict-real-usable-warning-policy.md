# Phase 159 - Strict Real Usable Warning Policy

Goal: keep long real-solver fills running when a solved row is usable but has diagnostic warnings.

Implemented:

- Strict real seed quality now accepts rows with:
  - `ev_source = texas_solver_action_evs`;
  - `quality_status = validated` or `warning`.
- Warning-quality rows are still reported in the seed result errors list as non-fatal warnings.
- Rows without real solver EVs, or with failed/unsupported/unknown quality, still fail strict real mode.
- Added tests for accepted warning rows and rejected non-real-EV rows.

Why this matters:

- The database can keep growing even when one solver node has a reviewable diagnostic warning.
- The warning remains visible in mass-fill status and issue diagnostics.
- Long fills no longer stop just because a real EV-backed row is marked `warning`.
