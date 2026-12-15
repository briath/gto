# Phase 154 - Decision Action Categories

Goal: make the JSON decision answer explain actions by actual EV quality, not by raw solver/parser labels alone.

Implemented:

- Real recommendations are ranked by EV first, then frequency.
- Only the highest-EV action is marked as `best`.
- Close lower-EV actions are marked as `plus_ev`.
- Positive but clearly worse actions are marked as `mixed`.
- Negative-EV actions are marked as `minus_ev`.
- `bad_actions` now includes all minus-EV actions and actions that lose at least 1 bb versus the best action.
- Russian per-action summaries now explain best, plus-EV, mixed, and minus-EV categories.

Why this matters:

- TexasSolver output can contain multiple actions with positive EV.
- A lower-EV action may still be technically profitable, but it should not be shown as equally best.
- The JSON API now better matches the product goal: show what a strong player would prefer, what is acceptable, and what should be avoided.

Still not solved:

- Categories are heuristic thresholds, not a full strategic explanation model.
- We still need combo-level frequency output for true GTO Wizard-style mixed strategies.
- Tournament ICM pressure is preserved in input context, but not yet solved by an ICM engine.
