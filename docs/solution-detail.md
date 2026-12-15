# Solution Detail

The solution detail API returns a normalized view of a solved or unsolved library node.

## Solved Solution

```http
GET /spot-library/solutions/{solution_id}/detail
```

Use this when a search result has `solution_id`.

## Unsolved Spot

```http
GET /spot-library/spots/{spot_id}/detail?config_id=...
```

Use this when a generated spot exists but no saved solution exists yet.

## Response Highlights

```json
{
  "status": "done",
  "node_path": "BTN_open_BB_call__flop_cbet33_call__turn_check_to_BTN",
  "range_profile": "btn_vs_bb_srp_turn_after_cbet_call",
  "recommended_action": {
    "label": "Bet 4.5",
    "ev_bb": 2.4,
    "frequency_percent": 65
  },
  "action_evaluations": [],
  "quality_status": "validated",
  "ev_source": "texas_solver_action_evs",
  "pack_context": {
    "pack_id": "pack_...",
    "pack_name": "BTN vs BB turn pack",
    "tags": {}
  }
}
```

The frontend detail panel uses this response directly, so it does not need to parse raw `analysis_json`, `settings_json`, or `situation_json`.

Phase 25 adds comparison and study-review actions to the detail panel:

```http
POST /spot-library/compare
POST /study-marks
GET /study-marks
DELETE /study-marks/{mark_id}
```
