# Phase 60: Candidate Promotion Presets

Goal: make candidate promotion repeatable by replacing hand-entered pack-size settings with named presets.

## Presets

- `smoke`: one-board viability check.
- `small`: small controlled branch for early solving.
- `standard`: default balanced candidate expansion.
- `broad`: wider branch coverage for later production runs.

## API Flow

1. Load presets:

```http
GET /knowledge-base/branch-candidate-promotion-presets
```

2. Preview with a preset:

```json
{
  "config_id": "solver-config-id",
  "preset_id": "smoke"
}
```

3. Override one preset value when needed:

```json
{
  "config_id": "solver-config-id",
  "preset_id": "smoke",
  "max_boards": 2
}
```

4. Promote with the same preset payload:

```json
{
  "config_id": "solver-config-id",
  "preset_id": "small",
  "auto_run": false
}
```

Preset values are applied first. Explicit request fields are applied after that, so manual fields always win.

## UI Flow

The Knowledge Base candidate promotion editor now has a preset selector. Selecting a preset fills the editable fields, and the user can still adjust board count, hands per board, textures, action tags, and range profile before previewing or promoting.

## Recommended Usage

Use this order when growing the solution base:

1. `smoke` to confirm the candidate can generate useful spots.
2. `small` to solve a small branch and inspect failures/readiness.
3. `standard` when the branch is stable.
4. `broad` only when the solver config and previous runs are healthy.
