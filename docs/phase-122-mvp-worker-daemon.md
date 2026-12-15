# Phase 122 - MVP Worker Daemon

Goal: let the MVP run worker operate as a supervised loop with heartbeat/status visibility.

## Implemented

- Database model `MvpWorkerStatus`.
- Repository helpers for worker upsert, heartbeat, stop, failure, and listing.
- Worker loop service `run_mvp_worker_loop`.
- CLI options:

```bash
python scripts/run_mvp_run_worker.py --loop --sleep-seconds 5 --max-jobs 1
```

- Optional loop controls:
  - `--max-loops`
  - `--worker-id`
  - `--stop-on-error`
  - `--json`
- API endpoints:
  - `GET /mvp/workers`
  - `GET /mvp/workers/{worker_id}`
- Worker API responses include stale heartbeat detection.
- MVP Dashboard shows queued run jobs, worker statuses, heartbeat age, and daemon command.

## Why

Phase 121 added a one-shot worker. Phase 122 makes the worker visible and loop-capable so the app can run durable jobs without keeping a dashboard request open.

## Safety

- Daemon mode is opt-in via `--loop`.
- `--max-jobs` is capped to 20.
- `--sleep-seconds` is clamped to at least 1.
- Failed jobs are not retried automatically.
- Stale worker statuses are shown but not deleted.

## Current Limits

- This is still a local/simple daemon, not a distributed worker pool.
- There is no distributed lock or heartbeat-based job recovery yet.
- Running job cancellation is not implemented.
- Worker status is health visibility, not full live progress streaming.

## Next Step

Add worker locking/claim semantics so multiple workers can run safely without picking the same queued run job.
