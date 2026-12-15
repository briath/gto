# Spot Library Schema

The spot library is separate from the analysis cache. Cache answers speed up repeated requests; the spot library is the long-term knowledge base.

## Tables

### `spot_definitions`

Stores normalized poker situations:

- `spot_id`
- `game`
- `format`
- `street`
- `position_family`
- `stack_depth_bb`
- `pot_type`
- `board_cards_json`
- `action_line`
- `situation_json`

### `solver_config_versions`

Stores solver assumptions:

- `config_id`
- `name`
- `solver_kind`
- `solver_version`
- `settings_hash`
- `settings_json`

### `solution_records`

Stores solver outputs for a spot/config pair:

- `solution_id`
- `spot_id`
- `config_id`
- `status`
- `analysis_json`
- `quality_status`
- `node_path`
- `ev_source`
- `run_dir`
- timestamps

## Stable IDs

`spot_id` is derived from position family, street, board, stack bucket, pot type, and action line hash.

`config_id` is derived from solver kind, optional solver version, and canonical `SolverSettings`.

`solution_id` is:

```text
{spot_id}__{config_id}
```

This lets the batch runner avoid duplicate work.
