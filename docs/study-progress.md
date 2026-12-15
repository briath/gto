# Study Progress

Study progress summarizes review queue activity.

## Endpoint

```http
POST /study-review/progress
```

## Request

```json
{
  "period": "custom",
  "mark_types": ["review", "hard", "mistake"],
  "statuses": ["open", "done", "snoozed"],
  "date_from": "2026-05-01",
  "date_to": "2026-05-31"
}
```

Empty `mark_types` or `statuses` means no filter for that dimension.

`period` can be `all`, `today`, `7d`, `30d`, or `custom`.
For `custom`, pass `date_from` and/or `date_to`.

## Response Highlights

```json
{
  "period_label": "custom",
  "total_marks": 12,
  "open_count": 7,
  "due_count": 3,
  "reviewed_count": 5,
  "average_review_count": 1.25,
  "reviewed_in_period": 4,
  "again_count": 1,
  "later_count": 1,
  "done_action_count": 2,
  "archive_action_count": 0,
  "again_rate": 0.25,
  "hard_mistake_share": 0.58,
  "due_open_ratio": 0.42,
  "street_distribution": {
    "turn": 6
  },
  "daily_review_counts": {
    "2026-05-15": 4
  },
  "leak_breakdown": [
    {
      "label": "turn / turn_barrel / btn_vs_bb_srp_turn_after_cbet_call",
      "total_marks": 3,
      "mistake_count": 2,
      "hard_count": 1
    }
  ],
  "top_due_items": []
}
```

The frontend uses this to render the `StudyProgressPanel`.

Review action counts come from `study_review_events`.
Current-state counts such as `open_count`, `due_count`, and `done_count` come from `study_marks`.
