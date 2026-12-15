# Phase 17: Background Batch Worker

Phase 17 turns the phase 16 batch runner into a controllable worker pipeline.

## Goal

Let PokerBOT build a local solution library without manually solving every spot from the UI.

The worker is still intentionally off-table: it solves saved study spots and does not read poker clients, automate actions, or provide live online-poker assistance.

## Implemented

- Worker CLI:

```powershell
.\scripts\run_batch_worker.ps1 -Once -MaxItems 100
```

- Python module:

```powershell
$env:PYTHONPATH="apps/api"
python -m app.workers.batch_worker --once --max-items 100
```

- Continuous mode:

```powershell
.\scripts\run_batch_worker.ps1 -MaxItems 100 -PollInterval 5
```

- Batch controls:
  - `POST /batch-solve/{batch_id}/pause`
  - `POST /batch-solve/{batch_id}/resume`
  - `POST /batch-solve/{batch_id}/cancel`
  - `POST /batch-solve/{batch_id}/retry-failed`

- Worker metadata on items:
  - `worker_id`
  - `attempt_count`
  - `locked_at`
  - `heartbeat_at`

- Batch progress fields:
  - `progress_percent`
  - `items_per_minute`
  - `estimated_seconds_remaining`
  - `last_processed_spot_id`
  - `cancelled_count`

- UI controls:
  - run next 5 items
  - pause
  - resume
  - retry failed items
  - cancel queued items
  - progress bar
  - polling refresh every 5 seconds

## Status Model

Batch statuses:

- `queued`: ready for the worker.
- `running`: at least one item is being processed.
- `paused`: worker should not pick new items.
- `done`: all items solved or skipped.
- `warning`: some items solved or skipped, but at least one failed.
- `failed`: all attempted work failed.
- `cancelled`: queued items were cancelled.

Item statuses:

- `queued`
- `running`
- `done`
- `failed`
- `skipped`
- `cancelled`

## Current Limits

- This is a lightweight worker, not a distributed queue like Celery/RQ.
- SQLite locking is good enough for local study usage, not for many concurrent machines.
- Heartbeat is stored when an item starts and finishes; continuous heartbeat during a long external solver process is a later improvement.
- The UI shows batch-level progress, not a full item detail table yet.

## Next Step

Phase 18 should add generated spot packs:

- board texture groups
- BTN vs BB flop packs
- selected turn/river runouts
- config-aware deduplication
- batch creation from generated packs rather than only saved solutions
