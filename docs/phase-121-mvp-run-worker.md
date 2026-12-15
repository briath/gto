# Phase 121 - MVP Run Worker

Goal: execute queued MVP run jobs outside the dashboard request path.

## Implemented

- Reusable service module `apps/api/app/core/mvp_run_jobs.py`.
- Shared execution path for API `execute` and the worker.
- Worker CLI script:

```bash
python scripts/run_mvp_run_worker.py --max-jobs 3
```

- Optional JSON output:

```bash
python scripts/run_mvp_run_worker.py --max-jobs 3 --json
```

- Worker behavior:
  - picks queued jobs oldest-first;
  - executes at most `--max-jobs` jobs;
  - stores results in each `MvpRunJob`;
  - leaves failed jobs failed;
  - can stop after first failure with `--stop-on-error`.
- Dashboard now shows the worker command when queued MVP run jobs exist.

## Why

Phase 120 introduced durable run jobs, but execution still lived inside API requests. Phase 121 gives the project a real worker entrypoint that can be launched manually, by Docker, Task Scheduler, CI, or a future supervisor.

## Current Limitations

- The worker is one-shot by default.
- It does not yet run as a daemon.
- It has no heartbeat table or distributed lock.
- It does not retry failed jobs automatically.

## Recommended Workflow

1. Create missing MVP batch from the dashboard.
2. Create one or more MVP run jobs.
3. Run:

```bash
python scripts/run_mvp_run_worker.py --max-jobs 3
```

4. Refresh MVP Dashboard and inspect coverage/readiness.

## Next Step

Add a supervised loop/daemon mode with heartbeat, active worker status, and safe cancellation support for running jobs.
