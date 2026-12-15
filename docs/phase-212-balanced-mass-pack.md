# Phase 212: Balanced BTN vs BB Flop Mass Pack

Phase 212 extends the persistent exact-solver manifest from 5000 to 6000
generated BTN vs BB flop study spots.

## Added

```text
config/kb_seed/btn_vs_bb_flop_mass_balanced_1000.json
```

Coverage:

- stack depths: `8`, `20`, `30`, `60`, and `100 bb`;
- 50 deterministic unpaired flop boards from board page offset `5`;
- 4 hero-hand samples per board;
- total: 1000 planned exact TexasSolver solutions.

The pack is appended to `config/kb_seed/mass_fill_plan.json`. Existing workers
continue without interruption and the continuation monitor can process the new
queue later.

PostgreSQL build queue:

- build: `kb_seed_522766145af674af`;
- batch: `7`;
- queued exact tasks: `1000`.
