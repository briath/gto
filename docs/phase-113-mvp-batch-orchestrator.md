# Phase 113: MVP Batch Solve Orchestrator

Goal: turn missing MVP coverage into a ready batch solve job.

## What Was Added

- `POST /mvp/coverage/create-missing-batch`.
- Dry-run mode for previewing the pack and batch plan without database writes.
- Normal mode that creates a missing coverage spot pack and a batch solve job.
- Batch counters in the response: queued and skipped.
- Tests for dry-run, normal creation, missing config, and response shape.

## How It Works

The endpoint uses the Phase 112 coverage map:

1. Reads top missing MVP cells.
2. Generates matching BTN vs BB SRP flop spots through the existing spot-pack generator.
3. In dry-run mode, returns the plan and sample spots.
4. In normal mode, persists the spot pack and creates a batch solve job.

The solver is not run automatically.

## Still Not Supported

- Automatic worker start after batch creation.
- Progress streaming from the batch worker.
- Multi-stack missing pack generation in one pack.
- Exact-ready coverage before the solver finishes and validates solutions.
