# Phase 126 - MVP Safe Running Cancel

Phase 126 adds safe cancellation for MVP run jobs that are already running.

## Why This Phase Exists

Before this phase, a queued MVP run job could be cancelled, but a running job could only be left alone or recovered later as stuck. That is too rough for real operation. A running worker needs a cooperative stop signal so it can finish the current chunk, persist partial progress, and release its claim cleanly.

## Implemented

- `MvpRunJob` now stores cancel request metadata:
  - `cancel_requested`
  - `cancel_requested_at`
  - `cancel_requested_by`
  - `cancel_reason`
- SQLite migration fallback for those columns.
- API cancel behavior:
  - `queued` jobs become `cancelled` immediately.
  - `running` jobs receive a cancel request and remain `running` until the worker reaches a checkpoint.
  - `done`, `failed`, and `cancelled` jobs are returned unchanged.
- Worker execution checks cancellation before and after each MVP chunk.
- Running jobs cancelled by request save partial `result_json`.
- Cancelled running jobs clear claim metadata.
- Worker summary includes `cancelled_count`.
- MVP Dashboard shows cancel-request state and allows cancelling running jobs.

## Worker Semantics

Cancellation is cooperative. The worker does not interrupt a solver call in the middle of a chunk. It stops at a safe checkpoint:

1. before starting the next chunk;
2. after finishing the current chunk.

If cancellation is detected, the run job is finalized with:

- `status = cancelled`
- `stopped_reason = cancel_requested`
- partial processed/done/failed deltas
- saved partial run result
- cleared claim fields

## Operator Flow

Cancel a queued or running job through the dashboard, or call:

```bash
POST /mvp/run-jobs/{run_id}/cancel
```

Optional payload:

```json
{
  "requested_by": "operator",
  "reason": "wrong batch parameters"
}
```

## Still Not Supported

- Force-killing a currently blocking external solver process.
- Pausing and resuming the same run job.
- Per-chunk websocket progress updates.
- Dedicated admin page for active job control.
