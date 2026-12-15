# Phase 119 - MVP Chunk Orchestrator

Goal: continue an MVP batch through several bounded chunks without turning the API into an unbounded background worker.

## Implemented

- Backend endpoint `POST /mvp/batch/{batch_id}/run-until-limit`.
- Dry-run planning for an existing MVP batch.
- Bounded synchronous run with:
  - `max_chunks` from 1 to 20;
  - `max_items_per_chunk` from 1 to 25;
  - hard cap of 250 possible items per request;
  - optional retry of failed items;
  - optional stop on error;
  - optional stop when the queue is empty.
- Per-iteration result rows with processed, done, failed, queued-after, and progress counters.
- Coverage before/after summary.
- MVP Dashboard controls for planning or running a chunk series.

## Why

Phase 118 created and ran only the first chunk. Phase 119 lets the user continue solving a batch in controlled series, which is much closer to the real workflow for filling the MVP database.

## Difference From `run-chunk`

`run-chunk` executes one bounded chunk. `run-until-limit` repeats the same safe chunk operation several times and returns a compact iteration history.

## Difference From A Future Worker

This is still a synchronous API request. It does not sleep, poll, stream progress, or keep solving forever. A future background worker can reuse the same response shape but should move long-running execution out of the request/response path.

## Recommended Workflow

1. Use `/mvp/recommended-config` from the dashboard.
2. Use `/mvp/solve-next` to create a missing batch and run the first chunk.
3. Use `/mvp/batch/{batch_id}/run-until-limit` to continue solving within safe limits.
4. Re-check MVP coverage and readiness after each series.

## Limitations

- It still depends on solver config quality.
- It does not activate a primary knowledge-base build automatically.
- It does not provide WebSocket progress.
- Demo/fake solver output is still only useful for pipeline testing.
