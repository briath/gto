# TexasSolver Output Schema Notes

TexasSolver `dump_result` writes a game tree JSON.

## Root Node Shape

The root/action-node shape observed in Phase 7/8:

```json
{
  "actions": ["CHECK", "BET 2.000000", "BET 5.000000"],
  "childrens": {
    "BET 2.000000": {
      "actions": ["CALL", "RAISE 28.000000", "FOLD"],
      "node_type": "action_node",
      "player": 1,
      "strategy": {
        "actions": ["CALL", "RAISE 28.000000", "FOLD"],
        "strategy": {
          "AsQs": [0.4, 0.1, 0.5]
        }
      }
    }
  },
  "node_type": "action_node",
  "player": 0,
  "strategy": {
    "actions": ["CHECK", "BET 2.000000", "BET 5.000000"],
    "strategy": {
      "AsQs": [0.7728, 0.225, 0.0022]
    }
  }
}
```

## Meaning

- `actions`: legal actions at the node.
- `childrens`: next nodes by action label.
- `node_type`: usually `action_node` or `chance_node`.
- `player`: TexasSolver internal player id. In our current HU adapter, `0` maps to hero/IP and `1` maps to villain/OOP.
- `strategy.actions`: action order for combo strategy arrays.
- `strategy.strategy[combo]`: frequencies for a private hand combo.

## EV Findings

The current `dump_result` tree contains strategy frequencies, but the observed root strategy output does not expose direct per-action EV fields. The Phase 8 parser therefore sets:

```json
{
  "has_real_ev": false,
  "has_real_frequencies": true,
  "ev_source": "not_available",
  "frequency_source": "texas_solver_strategy"
}
```

Future work can either find another TexasSolver output mode with EV/CVF data or compute EV separately from the solved tree.

## Phase 9 EV Contract / Phase 10 Export

Phase 9 kept the frequency-only behavior for unpatched TexasSolver output, but the parser learned future EV fields. Phase 10 patches the local TexasSolver fork to emit `action_evs_bb` at action nodes:

```json
{
  "actions": ["CHECK", "BET 2.000000"],
  "strategy": {
    "strategy": {
      "AsQs": [0.8, 0.2]
    },
    "action_evs_bb": {
      "AsQs": [0.12, 0.41]
    }
  }
}
```

Supported EV field names:

- `action_evs_bb`
- `action_evs`
- `action_ev`
- `action_values`
- `children_utilities`
- `evs`

When `action_evs_bb` is present, values are treated as big blinds. Other supported fields are treated as solver units and normalized by the situation big blind.

When real EV is present, recommendations are sorted by EV. When EV is absent, recommendations are sorted by GTO frequency and the UI shows `EV недоступен`.

## Chance Nodes

Phase 14 supports traversal through `chance_node` JSON when `dealcards` is present:

```json
{
  "node_type": "chance_node",
  "dealcards": {
    "Ah": {
      "actions": ["CHECK", "BET 4.000000"],
      "node_type": "action_node",
      "player": 1
    }
  }
}
```

The parser uses the full board from the current situation:

- 4th board card selects the turn `dealcards` child.
- 5th board card selects the river `dealcards` child.

If the card is not present in the dump, metadata reports a `chance_card_not_found:<card>` resolution.
