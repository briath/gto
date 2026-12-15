# MVP Batch Solve

Use MVP batch solve orchestration when `/mvp/coverage` shows missing cells and you want to prepare solver work.

## Dry Run

```text
POST /mvp/coverage/create-missing-batch
```

```json
{
  "config_id": "texas_solver_config_id",
  "name": "MVP missing batch",
  "max_cells": 6,
  "boards_per_cell": 2,
  "hands_per_cell": 2,
  "skip_existing": true,
  "dry_run": true
}
```

Dry run does not create a spot pack or batch. It returns selected cells, generated count, sample spots, and the generation request.

## Create Batch

Use the same request with:

```json
{
  "dry_run": false
}
```

The response includes:

- `pack`;
- `batch`;
- `generated_count`;
- `queued_count`;
- `skipped_count`;
- `next_step`.

## Run Solver

After batch creation, run either:

```text
POST /batch-solve/{batch_id}/run
```

or start the batch worker.

Batch creation does not mean advice is ready. MVP exact-ready coverage appears only after the solver writes validated EV-backed solution records.
