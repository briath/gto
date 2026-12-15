# Phase 117 - MVP Config Selector

Goal: remove the manual `config_id` bottleneck from the MVP Dashboard.

## Implemented

- Backend endpoint `GET /mvp/recommended-config`.
- Recommendation priority:
  - `texas_solver` first.
  - Other real solver configs second.
  - Demo/fake configs last.
  - If no configs exist, the response marks `needs_config=true`.
- API response exposes solver kind, version, real/demo flags, available config count, recommendation, and warnings.
- Frontend API type and client function for the recommended config endpoint.
- MVP Dashboard now loads a recommended config and auto-fills the missing batch form when the field is empty.
- Dashboard shows a config selector panel with real/demo status and an explicit "use config" action.

## Why

The MVP batch generator cannot create or run missing solves without a solver config. Before this phase, the user had to manually find and paste a `config_id`. This phase makes the dashboard self-guiding while still allowing manual override.

## Limitations

- It does not create a real TexasSolver config automatically.
- It does not validate the binary health of the selected real solver.
- Demo/fake configs are still allowed for pipeline tests, but the UI warns that they are not enough for a GTO-like MVP.

## Next Step

Use this selected config in the next MVP flow to make "create missing batch" and "run chunk" feel like one guided process.
