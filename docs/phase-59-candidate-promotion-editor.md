# Phase 59: Candidate Promotion Editor

Goal: let promotion preview and promotion use editable generation parameters instead of fixed defaults.

## Editable Parameters

Both preview and promote accept:

- `name`;
- `pot_bb`;
- `board_textures`;
- `hero_buckets`;
- `runout_textures`;
- `max_boards`;
- `hands_per_board`;
- `max_runouts_per_board`;
- `action_line_tags`;
- `range_profile_id`.

## Default Values

When a field is not provided, the backend uses conservative defaults:

- `pot_bb`: `6.5`;
- `board_textures`: `dry`, `wet`, `paired`;
- `hero_buckets`: `top_pair`, `flush_draw`, `air`;
- `runout_textures`: `blank`, `overcard`, `flush_completing`;
- `max_boards`: `6`;
- `hands_per_board`: `3`;
- `max_runouts_per_board`: `1`.

## Important Rule

Preview and promote should use the same override payload. This keeps the build aligned with what was previewed.

## UI

The Knowledge Base panel now has a compact candidate promotion editor. It can shrink the generated pack before promotion, which keeps solver work controlled.
