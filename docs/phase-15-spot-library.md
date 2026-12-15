# Phase 15: Spot Library And Solution Versioning

Phase 15 adds the storage foundation for a future knowledge base.

## Implemented

- `spot_definitions` table.
- `solver_config_versions` table.
- `solution_records` table.
- Stable `spot_id`.
- Stable `config_id`.
- Stable `solution_id`.
- API endpoints:
  - `POST /spot-library/spots`
  - `GET /spot-library/spots`
  - `GET /spot-library/spots/{spot_id}`
  - `POST /spot-library/configs`
  - `GET /spot-library/configs`
  - `GET /spot-library/solutions`
  - `GET /spot-library/solutions/{solution_id}`
  - `POST /spot-library/save-current`
- UI MVP:
  - save current analysis to library
  - list recent saved solutions

## Why This Matters

The app can now preserve solver results as knowledge records, not only temporary cache entries.

This prepares the next phase: a batch runner that can generate many spot solutions and resume safely.

## Current Limits

- No batch runner yet.
- No advanced library search/filter UI.
- No import/export bundle format yet.
- No external benchmark fields yet.
