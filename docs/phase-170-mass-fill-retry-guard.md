# Phase 170 - Mass Fill Retry Guard

Goal: allow long fill workers to recover failed items.

Implemented:

- Added `--allow-failures` to `scripts/kb_mass_fill_status.py`.
- The status command still reports failed items but can return exit code `0`.
- `scripts/run_mass_seed_fill.ps1` uses this mode for its pre-run Postgres guard.
- Existing `--retry-failed` logic can now run instead of being blocked by the guard.
- Added CLI regression coverage.

Why this matters:

- A transient Docker startup race can fail one solver item.
- The worker must retry that item instead of permanently stopping before the retry path.
