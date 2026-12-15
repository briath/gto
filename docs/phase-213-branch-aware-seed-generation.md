# Phase 213: Branch-Aware Seed Generation

Phase 213 lets exact-solver seed packs describe a flop action already taken by
the OOP player before the BTN decision.

## Added

- `flop_oop_action`: `check` or `bet`.
- `flop_oop_bet_fraction`: fraction of the root flop pot.
- Current table-state pot, current bet, amount to call, and BB remaining stack.
- Internal solver-tree root pot and effective stack overrides.

## Why Root Overrides Matter

TexasSolver builds the full postflop tree from the flop root. A JSON answer for
`BB bet -> BTN decision` must expose the current table state to the user while
still asking TexasSolver to build the original root tree before traversing into
the bet branch.

Existing check-to-BTN packs keep their previous behavior.
