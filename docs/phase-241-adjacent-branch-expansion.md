# Phase 241: Adjacent Branch Expansion

The reviewed persistent exact-fill manifest grows from 10,000 to 14,000
off-table flop study spots. Four new 1,000-spot packs reuse solver branches
that already passed real TexasSolver smoke validation:

- BTN facing BB donk 33% pot;
- BB facing BTN c-bet 33% pot;
- BB facing BTN c-bet 75% pot;
- BTN facing BB donk 75% pot.

Each expansion selects a different deterministic board slice and is tested
for zero overlap with its original adjacent-branch pack.
