# Study Marks

Study marks let the user build a lightweight personal review queue.

## Create

```http
POST /study-marks
```

```json
{
  "spot_id": "btn_vs_bb_flop_...",
  "config_id": "config_...",
  "mark_type": "review",
  "note": "Repeat this line later"
}
```

## List

```http
GET /study-marks
GET /study-marks?mark_type=review
GET /study-marks?spot_id=btn_vs_bb_flop_...
```

## Delete

```http
DELETE /study-marks/{mark_id}
```

Supported mark types:

- `review`
- `hard`
- `mistake`
- `favorite`

Phase 25 keeps this intentionally simple. Future phases can build review queues and spaced repetition on top of these marks.

Phase 26 adds queue fields:

- `status`
- `last_reviewed_at`
- `review_count`
- `next_review_at`

Marks can now be reviewed through `/study-review/queue` and `/study-review/{mark_id}/action`.
