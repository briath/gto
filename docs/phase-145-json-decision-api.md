# Phase 145 - JSON Decision API

Phase 145 adds the main GTO Wizard-like input path:

```text
table JSON -> PokerSituation -> real-answer pipeline -> categorized decision response
```

## Endpoint

```text
POST /decision/from-json
```

The endpoint accepts an external table-state JSON and returns:

- best action;
- plus-EV actions;
- mixed actions;
- minus-EV actions;
- bad actions;
- legal actions;
- warnings;
- source: exact library, similar library, queued, fallback, unsupported, or no solution.

## Required Input Blocks

```json
{
  "game": { "type": "nlhe", "format": "tournament", "street": "flop" },
  "hero": { "seat": 3, "position": "BTN", "cards": ["Ah", "Kh"], "stack": 42.5 },
  "players": [{ "seat": 2, "position": "BB", "stack": 38.0, "current_bet": 0, "status": "active" }],
  "board": ["As", "7d", "2c"],
  "pot": { "total": 5.5, "to_call": 0, "current_bet": 0 },
  "blinds": { "sb": 0.5, "bb": 1.0, "ante": 0 },
  "dealer": { "button_seat": 3 },
  "action_history": []
}
```

## Why Stacks And Bets Matter

The adapter preserves:

- hero stack;
- opponent stacks;
- active/folded status;
- current bet;
- pot size;
- blinds/antes;
- action history;
- tournament context.

It also derives stack pressure metadata:

- effective stack in BB;
- hero stack in BB;
- seats hero covers;
- seats covering hero;
- active opponent stacks.

This matters because GTO strategy changes with effective stack, SPR, pot odds, action line, and tournament pressure. "Pressuring with stack" is represented mathematically through EV, fold equity, stack distribution, and later ICM.

## CLI

```bash
python scripts/answer_from_json.py examples/decision_json/btn_vs_bb_flop_ready.json
```

## Examples

```text
examples/decision_json/btn_vs_bb_flop_ready.json
examples/decision_json/btn_vs_bb_flop_missing.json
examples/decision_json/invalid_missing_stack.json
examples/decision_json/tournament_pressure_example.json
```

## Current Limits

- The endpoint depends on the existing real-answer pipeline and current knowledge base coverage.
- If exact/similar solution is missing, it can queue a solve job.
- If `allow_mock_fallback=true`, it may return demo fallback, clearly marked as non-GTO.
- Full ICM solving is not implemented yet, but tournament context is preserved for later phases.
