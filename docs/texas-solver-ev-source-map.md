# TexasSolver EV Source Map

Phase 9 inspected the cloned TexasSolver console source to understand where real EV can come from.

## What The Current `dump_result` Emits

The console command `dump_result` calls `PokerSolver::dump_strategy`, which writes `this->solver->dumps(false, dump_rounds)` to JSON.

Relevant files:

- `third_party/solvers/TexasSolver-console/src/runtime/PokerSolver.cpp`
- `third_party/solvers/TexasSolver-console/src/solver/PCfrSolver.cpp`
- `third_party/solvers/TexasSolver-console/src/trainable/DiscountedCfrTrainable.cpp`

`PCfrSolver::reConvertJson` serializes action nodes with:

- `actions`
- `player`
- `childrens`
- `strategy`
- `node_type`

`DiscountedCfrTrainable::dump_strategy` serializes:

- `actions`
- `strategy[combo] = [frequency per action]`

It does not serialize action EV arrays.

## Where EV Exists Internally

During CFR traversal, `PCfrSolver::actionUtility` computes values that are EV-like:

- `all_action_utility[action_id]`: payoff vector for each action and hand.
- `payoffs[hand_id]`: strategy-weighted node payoff for each hand.
- `regrets[action, hand] = all_action_utility[action][hand] - payoffs[hand]`.

Terminal/showdown utility functions also compute payoff vectors:

- `terminalUtility`
- `showdownUtility`
- `chanceUtility`

These values are available while training traversals are running. They are not persisted into `Trainable` and are not available in the current JSON dump.

## Phase 9 Decision

For Phase 9 we did not patch TexasSolver C++ yet. Instead:

- Keep current real TexasSolver output as frequency-only when no EV fields exist.
- Add a parser contract for future EV output fields such as `action_evs_bb`, `action_evs`, `action_values`, or `children_utilities`.
- Rank actions by real EV when such fields are present.
- Continue ranking by GTO frequency when EV is unavailable.

This keeps the app honest today and makes the next C++ experiment small: add action EV arrays to the JSON dump, then the Python layer will already understand them.

## Next C++ Experiment

To expose real EV from TexasSolver, we likely need one of these approaches:

- Add a post-training evaluation pass that computes action utilities at the requested node using the final average strategy.
- Store last action utility vectors in an auxiliary structure during a dedicated evaluation traversal.
- Extend `PCfrSolver::dumps` / `reConvertJson` to include `action_evs_bb` for each combo at action nodes.

The safest route is a separate evaluation pass after training, because normal CFR iterations update regrets and should not be reused directly as final displayed EV without clear semantics.

## Phase 10 Implementation

Phase 10 adds a minimal read-only evaluation path to the local TexasSolver fork:

- `PCfrSolver::dump_evaluation_mode` switches CFR traversal to read-only mode.
- In read-only mode, action nodes use `Trainable::getAverageStrategy()`.
- In read-only mode, `actionUtility` does not call `updateRegrets`.
- `PCfrSolver::dumpActionEvs` evaluates each child action at an action node.
- The output is normalized by legal opponent reach mass for the hero combo.
- `reConvertJson` writes `strategy.action_evs_bb[combo] = [EV per action]`.

This is a practical first EV export for the current HU flop scope. The semantics are closer to a post-training policy evaluation than to raw CFR regrets.

Known limitations:

- It is not yet independently validated against another commercial solver.
- It uses the existing TexasSolver utility traversal and current tree abstraction.
- Future-street/chance-node EV traversal is still limited by our current node-matching layer.
- The patched solver is a local third-party fork; AGPL obligations matter if distributed.
