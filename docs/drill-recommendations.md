# Drill Recommendations

Drill recommendations build a focused training session from study marks and review history.

## Endpoint

```http
POST /study-review/drills/recommendations
```

## Request

```json
{
  "period": "30d",
  "mark_types": ["mistake", "hard", "review"],
  "streets": ["flop", "turn"],
  "action_lines": [],
  "range_profiles": [],
  "include_done": false,
  "limit": 20
}
```

Empty `streets`, `action_lines`, or `range_profiles` means no filter for that dimension.

## Response Highlights

```json
{
  "total_count": 12,
  "period_label": "last 30 days",
  "limit": 20,
  "reason_summary": {
    "mistake": 5,
    "due": 7,
    "again": 2,
    "leak_group": 4
  },
  "items": [
    {
      "mark_id": 42,
      "priority_score": 140,
      "reason": "ошибка, пора повторить, в проблемной группе turn / turn_barrel",
      "street": "turn",
      "action_line": "turn_barrel",
      "range_profile": "btn_vs_bb_srp_turn_after_cbet_call"
    }
  ]
}
```

## Difference From Review Queue

The review queue is a filtered list of marks.

Drill recommendations are sorted by training priority. They combine mark severity, due status, review count, recent `again` actions, and leak groups.

## Current Scoring

- `mistake`: high base priority.
- `hard`: medium-high base priority.
- `review`: normal base priority.
- `favorite`: low base priority.
- due now: bonus.
- no previous reviews: bonus.
- recent `again`: bonus.
- top leak group: bonus.
- done: penalty unless excluded.
- archived: always excluded.
