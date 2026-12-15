# MVP Solve Runner

The MVP solve runner is the controlled way to advance a missing MVP batch.

## Check Batch Status

```text
GET /mvp/batch/{batch_id}/status
```

Returns:

- batch counters;
- linked MVP pack;
- MVP coverage percent;
- MVP exact-ready percent;
- whether the batch can continue;
- the recommended next step.

## Run A Chunk

```text
POST /mvp/batch/{batch_id}/run-chunk
```

```json
{
  "max_items": 3,
  "retry_failed": false,
  "stop_on_error": false
}
```

The endpoint validates that the batch belongs to the MVP scope, then runs at most `max_items` queued items.

## Recommended Loop

1. Create a missing MVP batch through `/mvp/coverage/create-missing-batch`.
2. Read `/mvp/batch/{batch_id}/status`.
3. Run `/mvp/batch/{batch_id}/run-chunk`.
4. Read status again.
5. Repeat until `queued_count=0`.
6. Check `/mvp/coverage` and `/mvp/readiness`.

## Important

Batch progress is not the same as exact-ready GTO coverage. Exact-ready coverage requires solved records with:

- `status=done`;
- real solver config;
- `quality_status=validated`;
- `ev_source=texas_solver_action_evs`.
