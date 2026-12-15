# Phase 120 - MVP Run Jobs

Goal: add a durable job wrapper for bounded MVP solving.

## Implemented

- Database model `MvpRunJob`.
- Repository helpers for creating, listing, reading, executing-state updates, failure, completion, and cancellation.
- API endpoints:
  - `POST /mvp/run-jobs`
  - `GET /mvp/run-jobs`
  - `GET /mvp/run-jobs/{run_id}`
  - `POST /mvp/run-jobs/{run_id}/execute`
  - `POST /mvp/run-jobs/{run_id}/cancel`
- A run job stores the parameters for `run-until-limit`.
- `start_immediately=true` executes the job synchronously and stores the result JSON.
- Done jobs return the parsed `MvpRunUntilLimitResponse`.
- Failed jobs store a readable error.
- MVP Dashboard can create, execute, cancel, refresh, and inspect recent run jobs.

## Why

Phase 119 still required the HTTP request to own the whole chunk series. Phase 120 creates a durable task record. The execution is still synchronous for now, but the product contract is already `run_id` based.

## Difference From `run-until-limit`

`run-until-limit` immediately executes a bounded chunk series and returns the result.

`run-jobs` creates a persistent record first. The same bounded run can be executed now or later, and its result remains available after the request finishes.

## Current Limitation

This is not a true background worker yet. The `execute` endpoint still performs solving inside the request. The next step is to let a worker process pick up queued run jobs.

## Recommended Workflow

1. Create an MVP missing batch through the dashboard.
2. Create an MVP run job for that batch.
3. Execute it immediately or leave it queued.
4. Review saved result, coverage, and readiness.
5. Repeat with another run job if more queued items remain.
