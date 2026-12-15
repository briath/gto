# Solution Comparison

The comparison API compares saved solutions for the same `spot_id` across two solver configs.

## Endpoint

```http
POST /spot-library/compare
```

## Request

```json
{
  "spot_id": "btn_vs_bb_flop_...",
  "base_config_id": "config_base",
  "compare_config_id": "config_compare"
}
```

## Response

```json
{
  "spot_id": "btn_vs_bb_flop_...",
  "base": {
    "config_id": "config_base",
    "status": "done"
  },
  "compare": {
    "config_id": "config_compare",
    "status": "done"
  },
  "deltas": [
    {
      "action_key": "bet:4.5",
      "label": "Bet 4.5",
      "delta_ev_bb": -0.7,
      "delta_frequency_percent": -17
    }
  ],
  "summary": "Largest EV delta: Bet 4.5 -0.70bb."
}
```

Actions are matched by `action_type` and rounded `amount`, so different bet trees can still be compared without crashing.
