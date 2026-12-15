# Solution Library Search

The solution library search API finds generated study spots and their saved solver answers.

## Endpoint

```http
POST /spot-library/search
```

## Example

```json
{
  "street": "turn",
  "position_family": "BTN_vs_BB",
  "action_line_tags": ["turn_barrel"],
  "range_profile_ids": ["btn_vs_bb_srp_turn_after_cbet_call"],
  "solved_status": "solved",
  "quality_status": "validated",
  "limit": 50,
  "offset": 0
}
```

## Response Shape

```json
{
  "total_count": 1,
  "limit": 50,
  "offset": 0,
  "items": [
    {
      "spot_id": "btn_vs_bb_turn_...",
      "solution_id": "solution_...",
      "pack_id": "pack_...",
      "config_id": "config_...",
      "status": "done",
      "street": "turn",
      "position_family": "BTN_vs_BB",
      "board_cards": ["Qh", "7s", "3d", "Kc"],
      "hero_cards": ["As", "Qs"],
      "node_path": "BTN_open_BB_call__flop_cbet33_call__turn_check_to_BTN",
      "range_profile": "btn_vs_bb_srp_turn_after_cbet_call",
      "recommended_action": "Bet 4.5",
      "best_ev_bb": 2.4,
      "quality_status": "validated"
    }
  ]
}
```

## Why It Matters

This is the first local GTO-library browsing layer:

```text
generate spots -> solve in batch -> search solved nodes -> review strategy
```

The API is intentionally simple in Phase 23. It favors correctness and clear metadata over premature indexing.

Phase 24 adds detail endpoints for opening a search result:

```http
GET /spot-library/solutions/{solution_id}/detail
GET /spot-library/spots/{spot_id}/detail?config_id=...
```
