# Batch Runner

The batch runner solves saved spot-library entries with a selected solver config.

## Data Model

`batch_solve_jobs` stores the batch header:

- name
- config_id
- status
- total/queued/running/done/failed/skipped counters
- cancelled counter
- progress percent
- items per minute
- estimated remaining seconds
- last processed spot id
- last_error
- timestamps

`batch_solve_items` stores one spot inside a batch:

- batch_id
- spot_id
- solution_id
- status
- worker_id
- attempt_count
- error
- locked_at
- heartbeat_at
- timestamps

## API Flow

1. Save or create spot definitions through `/spot-library/spots`, or generate them through `/spot-packs/generate`.
2. Save or create solver config versions through `/spot-library/configs`.
3. Create a batch manually or from a pack:

```http
POST /batch-solve
```

```http
POST /spot-packs/{pack_id}/create-batch
```

```json
{
  "name": "BTN vs BB flop pack",
  "spot_ids": ["spot_..."],
  "config_id": "config_...",
  "skip_existing": true
}
```

4. Run part of the batch:

```http
POST /batch-solve/{batch_id}/run
```

```json
{
  "max_items": 10,
  "retry_failed": false,
  "stop_on_error": false
}
```

5. Read progress:

```http
GET /batch-solve/{batch_id}
```

## Status Rules

- `queued`: waiting to be solved.
- `running`: at least one item is currently running.
- `done`: all items are either solved or skipped.
- `warning`: at least one item failed, but at least one item solved or skipped.
- `failed`: all processed items failed and nothing solved or skipped.

Item statuses:

- `queued`
- `running`
- `done`
- `failed`
- `skipped`

## CLI Helper

Run a batch against a local API server:

```powershell
.\scripts\run_batch_solve.ps1 -BatchId 1 -MaxItems 10
```

Retry failed items:

```powershell
.\scripts\run_batch_solve.ps1 -BatchId 1 -RetryFailed
```

## Background Worker

Run once:

```powershell
.\scripts\run_batch_worker.ps1 -Once -MaxItems 100
```

Run continuously:

```powershell
.\scripts\run_batch_worker.ps1 -MaxItems 100 -PollInterval 5
```

Run one batch:

```powershell
.\scripts\run_batch_worker.ps1 -BatchId 1 -Once
```

## Controls

Pause:

```http
POST /batch-solve/{batch_id}/pause
```

Resume:

```http
POST /batch-solve/{batch_id}/resume
```

Cancel queued items:

```http
POST /batch-solve/{batch_id}/cancel
```

Retry failed items:

```http
POST /batch-solve/{batch_id}/retry-failed
```

## Safety Boundary

This runner builds an off-table training and study library. It does not read poker client screens, automate actions, or provide live online-poker assistance.
