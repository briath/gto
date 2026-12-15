# Phase 214: BTN Facing BB Donk 33 Exact Pack

Phase 214 defines the first adjacent flop branch pack for the persistent exact
TexasSolver queue.

## Branch

```text
BTN open 2.5bb -> BB call -> flop BB bet 33% pot -> BTN decision
```

## Pack

```text
config/kb_seed/btn_vs_bb_flop_donk33_tournament_1000.json
```

Coverage:

- stack depths: `10`, `15`, `25`, `50`, and `80 bb`;
- 50 deterministic unpaired flop boards;
- 4 BTN hero-hand samples per board;
- total: 1000 planned exact TexasSolver solutions.

This branch is intentionally separate from the check-to-BTN model scope.
Approximate MLP answers remain unavailable for donk-bet decisions until a
separate reviewed dataset and model are created.
