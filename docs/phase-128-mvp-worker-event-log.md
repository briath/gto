# Phase 128 - MVP Worker Event Log

Phase 128 adds an append-only event log for MVP run jobs and workers.

## Why This Phase Exists

Progress snapshots show the latest state, but operators also need history. The event log records the lifecycle of a run job: creation, claiming, start, progress, cancellation, recovery, failure, and completion.

## Implemented

- New database table: `mvp_run_events`.
- Event fields:
  - `run_id`
  - `batch_id`
  - `worker_id`
  - `event_type`
  - `message`
  - `metadata_json`
  - `created_at`
- Repository helpers:
  - `create_mvp_run_event`
  - `list_mvp_run_events`
  - `list_recent_mvp_run_events`
- API schemas:
  - `MvpRunEventRead`
  - `MvpRunEventListResponse`
- API endpoints:
  - `GET /mvp/run-jobs/{run_id}/events`
  - `GET /mvp/run-events`
- Lifecycle event writing for:
  - `created`
  - `claimed`
  - `started`
  - `progress`
  - `done`
  - `failed`
  - `cancel_requested`
  - `cancelled`
  - `recovered`
- MVP Dashboard shows the latest run events in the MVP run jobs panel.

## Operator Flow

Read timeline for one run job:

```bash
GET /mvp/run-jobs/{run_id}/events
```

Read recent global MVP run events:

```bash
GET /mvp/run-events?limit=20
```

Filter by event type:

```bash
GET /mvp/run-events?limit=20&event_type=failed
```

## Still Not Supported

- Event retention/compaction policy.
- Dedicated operator timeline page.
- Streaming event updates over websocket.
- Cross-worker correlation ids beyond `worker_id` and `run_id`.
