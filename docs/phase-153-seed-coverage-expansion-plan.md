# Phase 153 - Seed Coverage Expansion Plan

## Goal

Prepare the next mass-fill packs before solving beyond the first 1000 BTN vs BB flop spots.

The project should grow the database in controlled, named packs instead of one giant untraceable run.

## Added Configs

Current active pack:

```text
config/kb_seed/btn_vs_bb_flop_mass_1000.json
```

Next shallow/medium BTN vs BB page:

```text
config/kb_seed/btn_vs_bb_flop_mass_next_1000.json
```

Deep-stack BTN vs BB page:

```text
config/kb_seed/btn_vs_bb_flop_mass_deep_1000.json
```

Each generated pack contains:

- 50 flop boards;
- 4 hero hands per board, filtered through the default solver IP range;
- 5 stack depths;
- 1000 generated spots total.

## Generator Changes

Seed configs now support:

```json
{
  "board_selection_offset": 1
}
```

This lets adjacent packs use different deterministic board pages while keeping generation reproducible.

## Fill Order

1. Finish `btn_vs_bb_flop_mass_1000_v1`.
2. Build and solve `btn_vs_bb_flop_mass_next_1000_v1`.
3. Build and solve `btn_vs_bb_flop_mass_deep_1000_v1`.
4. Only after these are stable, add SB vs BB and BB vs UTG packs with correct range profiles and action lines.

## Why Not Add Every Position Immediately

Other position families need range/profile validation before real solving. BTN vs BB already has the best-tested real-solver path, so it is safer to expand there first, then branch outward.
