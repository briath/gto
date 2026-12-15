# Phase 124 - MVP Stuck Job Recovery

Phase 124 adds a recovery layer for MVP run jobs that were left claimed or running after a worker stopped unexpectedly.

## Why This Phase Exists

Phase 123 introduced claim leases so two workers do not pick the same queued run job. That protects the queue, but it leaves one important operational gap: if a worker dies after moving a job to `running`, the job can stay stuck forever.

This phase gives the app a safe way to find and repair those rows.

## Implemented

- Recovery service: `recover_stuck_mvp_run_jobs`.
- API endpoint: `POST /mvp/run-jobs/recover-stuck`.
- CLI mode:
  - `python scripts/run_mvp_run_worker.py --recover-stuck --recover-dry-run --json`
  - `python scripts/run_mvp_run_worker.py --recover-stuck`
- Worker startup recovery before claiming more queued jobs.
- Dashboard controls to preview and apply stuck job recovery.
- Recovery response models with selected/recovered counts and per-job reasons.

## Recovery Rules

The recovery service selects only `queued` and `running` jobs.

- `queued` with expired claim: clear the claim.
- `running` with expired claim: move back to `queued`, clear the claim, and store a recovery note in `error`.
- `running` with stale heartbeat: move back to `queued`, clear the claim, and store a recovery note.
- `done`, `failed`, and `cancelled` are never recovered.

Recovery does not increment `attempt_count`; only a new worker claim increments attempts.

## Operator Workflow

1. Preview:
   ```bash
   python scripts/run_mvp_run_worker.py --recover-stuck --recover-dry-run --json
   ```

2. Apply:
   ```bash
   python scripts/run_mvp_run_worker.py --recover-stuck
   ```

3. Continue the worker:
   ```bash
   python scripts/run_mvp_run_worker.py --loop --sleep-seconds 5 --max-jobs 1
   ```

The dashboard provides the same flow with "Найти зависшие" and "Восстановить".

## Still Not Supported

- Real distributed row locking with Postgres `SKIP LOCKED`.
- Mid-solve heartbeat renewal inside long-running external solver calls.
- Manual per-job admin override from a dedicated operations page.
- Automatic alerting when recovery finds many stuck jobs.
