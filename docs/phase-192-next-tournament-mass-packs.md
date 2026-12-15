# Phase 192 - Next Tournament Mass Packs

Goal: keep the exact BTN vs BB flop library growing after the initial 3000 spots.

Implemented:

- Added two deterministic real-solver seed configs:
  - `btn_vs_bb_flop_mass_tournament_1000.json`;
  - `btn_vs_bb_flop_mass_mid_1000.json`.
- Added them to `config/kb_seed/mass_fill_plan.json`.
- New tournament-oriented stack buckets:
  - 10, 15, 25, 50, 80bb;
  - 12, 18, 35, 45, 70bb.
- Each pack covers 50 boards x 4 hero hands x 5 stack depths = 1000 exact-solution tasks.
- Added regression coverage.

The combined manifest target is now 5000 generated BTN vs BB flop spots.
