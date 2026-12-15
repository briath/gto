# Phase 8: Real Solver Parser

Phase 8 turns the real TexasSolver smoke output into a safer app-level decision response.

## Implemented

- Structured parser objects for TexasSolver nodes and decisions.
- Root/action-node parser for real TexasSolver tree JSON.
- Hero combo lookup with direct and reverse card order support.
- Action history traversal through `childrens` for action nodes.
- Controlled marking for unsupported `chance_node` traversal.
- Explicit metadata for real frequencies vs unavailable EV.
- UI display that shows `EV: -` when real EV is unavailable.
- Parser fixtures and tests for real root strategy shape.

## Current Behavior

For a real TexasSolver node, the app extracts:

- action labels;
- action amounts;
- GTO frequency for hero combo;
- recommended action by highest frequency;
- metadata describing node path and data sources.

It does not yet extract true EV.

## Metadata Contract

```json
{
  "solver_output_schema": "texas_solver_tree_json",
  "node_path": "root",
  "node_type": "action_node",
  "node_player": 0,
  "node_resolution": "resolved",
  "hero_combo": "AsQs",
  "has_real_ev": false,
  "has_ev_like_fields": false,
  "has_real_frequencies": true,
  "ev_source": "not_available",
  "frequency_source": "texas_solver_strategy",
  "strategy_source": "node_strategy"
}
```

## Remaining Work

- Extract or compute real EV per action.
- Traverse future-street `chance_node` branches.
- Map richer preflop/flop action histories to exact solver tree paths.
- Replace fixed TexasSolver sample ranges with user-configurable ranges.
