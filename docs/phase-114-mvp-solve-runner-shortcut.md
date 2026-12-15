# Phase 114: MVP Solve Runner Shortcut

Goal: safely run MVP batch solve jobs in small chunks and immediately report MVP progress.

## What Was Added

- `GET /mvp/batch/{batch_id}/status`.
- `POST /mvp/batch/{batch_id}/run-chunk`.
- MVP ownership checks before a batch can be run through MVP endpoints.
- Chunk limits: `max_items` defaults to 3 and is capped at 25.
- Coverage before/after summaries for chunk runs.
- Tests for status, chunk limit, missing batch, non-MVP rejection, and request validation.

## MVP Batch Checks

A batch is accepted by MVP endpoints only when it can be linked back to a spot pack with:

- `position_family=BTN_vs_BB`;
- `street=flop`;
- `action_line_template_id=flop_probe_check_to_ip`;
- `stack_bb` equal to 30 or 40;
- most pack spots passing the MVP situation checker.

## Why Chunk Mode

Real solver runs can be slow. Chunk mode lets the operator process a few queued items, check coverage/readiness, then continue deliberately.

## Still Not Supported

- Automatic continuous worker start from the MVP endpoint.
- WebSocket progress streaming.
- Automatic knowledge-base activation after a batch finishes.
- Exact-ready coverage when solver output is not validated and EV-backed.
