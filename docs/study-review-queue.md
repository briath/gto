# Study Review Queue

The review queue is built from study marks.

## Load Queue

```http
POST /study-review/queue
```

```json
{
  "mark_types": ["review", "hard", "mistake"],
  "status": "open",
  "due_only": false,
  "limit": 20,
  "offset": 0
}
```

The response includes each mark and a full solution detail context, so the frontend can open a spot without making extra detail requests.

## Apply Action

```http
POST /study-review/{mark_id}/action
```

```json
{
  "action": "again"
}
```

Actions:

- `done`: marks the item done and increments review count.
- `again`: keeps it open and due now.
- `later`: snoozes it for one day.
- `archive`: hides it from the active queue.

## Statuses

- `open`
- `done`
- `snoozed`
- `archived`

Phase 26 intentionally keeps scheduling simple. A later phase can add spaced repetition scoring and richer progress analytics.

Phase 27 adds `/study-review/progress`, which summarizes queue counts, review counts, poker context distributions, daily reviews, and top due items.
