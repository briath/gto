# Phase 152 - Mass Fill Control Center

## Goal

Make large knowledge-base filling observable and safer before expanding beyond the first 1000 generated flop spots.

## Implemented

- Added `app.core.mass_fill_control`.
- Added CLI status helper:

```powershell
python scripts/kb_mass_fill_status.py --strict-db
```

- Added a strict database guard for long fills:
  - blocks SQLite;
  - expects Postgres;
  - prevents accidental long-running seed solves against `pokerbot.db`.
- Extended `scripts/run_mass_seed_fill.ps1` so every long worker checks the runtime database before solving.
- Added tests for:
  - SQLite guard;
  - Postgres acceptance;
  - seed build report counts;
  - CLI JSON output.

## Current Operational State

The active mass pack is:

```text
config/kb_seed/btn_vs_bb_flop_mass_1000.json
```

The working database is Postgres:

```text
postgresql+psycopg2://pokerbot:pokerbot@127.0.0.1:5433/pokerbot
```

The background fill worker can be checked with:

```powershell
python scripts/kb_mass_fill_status.py --strict-db --config config/kb_seed/btn_vs_bb_flop_mass_1000.json
```

## Why This Matters

Before solving tens of thousands of spots, we need a reliable command that tells us:

- which seed configs exist;
- which builds exist;
- how many spots are planned, queued, running, done, and failed;
- whether done solutions are validated, EV-backed, and real;
- whether the current database is safe for long fills.

This phase makes the filling process controllable instead of opaque.

## Next

Phase 153 should add a broader set of seed configs for the next useful coverage families, starting with more BTN vs BB flop boards and then SB vs BB / BB vs UTG.
