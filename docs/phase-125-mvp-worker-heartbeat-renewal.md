# Phase 125 - MVP Worker Heartbeat Renewal

Phase 125 keeps MVP run jobs alive while a worker is actively processing long chunk series.

## Why This Phase Exists

Phase 124 can recover stuck `running` jobs. Without renewal during long execution, a valid worker could look stale and be recovered by mistake. This phase renews the active run claim around each chunk and updates worker heartbeat metadata.

## Implemented

- `execute_mvp_run_job` now builds a heartbeat callback for claimed jobs.
- `run_mvp_batch_until_limit` accepts an optional heartbeat callback.
- The callback renews `heartbeat_at` and `claim_expires_at` before/after MVP chunks.
- Renewal checks claim ownership through `renew_mvp_run_claim_for_worker`.
- Worker status heartbeat is refreshed while the run is active.
- Worker summaries include `heartbeat_renewal_count`.
- CLI text/JSON output exposes heartbeat renewal count.
- MVP Dashboard shows the last run-job heartbeat in the claim column.

## Safety Rules

- A worker can renew only a job claimed by the same `worker_id`.
- If ownership is lost, renewal raises a clear error instead of overwriting another worker's claim.
- Recovery from phase 124 ignores `running` jobs with live claims and fresh heartbeat.

## Operator Notes

Normal worker command remains:

```bash
python scripts/run_mvp_run_worker.py --loop --sleep-seconds 5 --max-jobs 1
```

For JSON monitoring:

```bash
python scripts/run_mvp_run_worker.py --max-jobs 1 --json
```

Look at `heartbeat_renewal_count` to confirm that active jobs are renewing their lease during execution.

## Still Not Supported

- Heartbeat from inside one single blocking external solver process.
- Postgres `SKIP LOCKED` row locking.
- Live websocket progress streaming.
- Separate admin controls for force-pausing active jobs.
