# Phase 123 - MVP Worker Claims

Goal: make MVP run jobs safer when multiple workers or API executions are active.

## Implemented

- Claim fields on `MvpRunJob`:
  - `claimed_by`
  - `claimed_at`
  - `heartbeat_at`
  - `claim_expires_at`
  - `attempt_count`
- Repository helpers:
  - `claim_next_mvp_run_job`
  - `claim_specific_mvp_run_job`
  - `release_expired_mvp_run_claims`
  - `renew_mvp_run_claim`
  - `clear_mvp_run_claim`
- Worker execution now claims queued jobs before running them.
- API execute claims jobs as `api-execute`.
- Completed and failed jobs clear claim fields after execution.
- Run job API responses expose claim metadata and `is_claim_expired`.
- MVP Dashboard shows claim owner and attempt count in the run jobs table.

## Why

Phase 122 made the worker loop-capable, but two workers could theoretically see the same queued job. Claims add a lease so only one worker owns a job at a time, and expired claims can be released.

## Limitations

- This is a lightweight lease, not a database-level `SKIP LOCKED` implementation.
- It is suitable for local MVP and simple worker pools.
- Full distributed locking and heartbeat recovery can be added later.

## Recommended Use

Run multiple local workers only after this phase:

```bash
python scripts/run_mvp_run_worker.py --loop --worker-id worker-a
python scripts/run_mvp_run_worker.py --loop --worker-id worker-b
```

Each worker claims queued run jobs independently.
