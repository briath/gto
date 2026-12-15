# Phase 112: MVP Coverage Builder

Goal: turn the first MVP scope into a concrete coverage map and missing-spot generator.

## What Was Added

- `apps/api/app/core/mvp_coverage.py`.
- `GET /mvp/coverage`.
- `POST /mvp/coverage/generate-missing-preview`.
- `POST /mvp/coverage/create-missing-pack`.
- Coverage schemas for target cells, missing previews, and missing packs.
- Documentation in `docs/mvp-coverage.md`.
- Tests for empty coverage, exact-ready coverage, non-MVP exclusion, preview, and pack creation.

## Coverage Cell

The MVP coverage cell is:

```text
stack_bucket + board_texture + hero_bucket + action_line
```

Current target dimensions:

- stack bucket: `30bb`, `40bb`;
- board texture: `dry`, `wet`, `paired`, `broadway`, `low`, `monotone`;
- hero bucket: `top_pair`, `overpair`, `second_pair`, `flush_draw`, `straight_draw`, `overcards`, `air`;
- action line: `check_to_ip_single_raised_pot`.

## How It Works

The coverage builder reads saved spot definitions and solution records.

- A cell is `missing` when no saved MVP spot covers it.
- A cell is `has_spot` when a spot exists but no solution exists.
- A cell is `has_solution` when a solution exists but is not exact-ready.
- A cell is `exact_ready` when the solution is done, real-solver, validated, and EV-backed.

## Still Not Supported

- Multiple stack buckets in one generated spot pack.
- Weighted solver quality by EV loss or exploitability.
- Automatic solver execution immediately after creating the missing pack.
- Full GTO Wizard-scale coverage.
