# Phase 127 - MVP Worker Progress Snapshots

Phase 127 makes MVP run jobs observable while they are still running.

## Why This Phase Exists

The worker can now claim, heartbeat, recover, and safely cancel jobs. The remaining operator problem was visibility: before this phase, a user usually saw useful run details only after the whole run job finished.

Progress snapshots give the API, CLI, and dashboard a lightweight current-state view.

## Implemented

- `MvpRunJob` progress fields:
  - `progress_json`
  - `last_progress_at`
  - `current_chunk_index`
  - `processed_chunks_count`
- SQLite migration fallback for the new columns.
- Progress schemas:
  - `MvpRunProgressSnapshot`
  - `MvpRunProgressChunk`
- Repository helpers:
  - `save_mvp_run_progress`
  - `clear_mvp_run_progress`
- `run_mvp_batch_until_limit` accepts `on_progress`.
- Worker execution saves progress:
  - when the run starts;
  - before each chunk;
  - after each chunk;
  - at final stop.
- `MvpRunJobRead` includes progress metadata and parsed progress.
- API endpoint:
  - `GET /mvp/run-jobs/{run_id}/progress`
- Worker JSON summary includes latest progress snapshots for processed jobs.
- MVP Dashboard shows chunk progress and last progress time in the run-jobs table.

## Snapshot Contents

Each snapshot stores:

- run and batch ids;
- run status;
- current chunk and processed chunk counts;
- requested chunk sizing;
- total processed/done/failed deltas;
- queued/failed counts after the latest known chunk;
- stopped reason and last note;
- latest chunk summary;
- update timestamp.

## Operator Flow

Read full job:

```bash
GET /mvp/run-jobs/{run_id}
```

Read only progress:

```bash
GET /mvp/run-jobs/{run_id}/progress
```

The dashboard also shows progress in the MVP run jobs table.

## Still Not Supported

- Push-based websocket progress updates.
- Progress emitted from inside one blocking external solver call.
- Per-card/per-combo progress inside a single solver chunk.
- Historical progress timeline; only the latest snapshot is retained.
