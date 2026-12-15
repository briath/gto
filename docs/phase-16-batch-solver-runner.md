# Phase 16: Batch Solver Runner

Phase 16 adds the first batch runner for building a local solution library from saved spots.

## Goal

Run many saved `spot_id + config_id` pairs through the configured solver without clicking each spot manually.

This matters because a GTO Wizard-like trainer needs a prepared solution library. The UI should query saved solutions quickly, while heavy solver work can happen in controlled batches.

## Implemented

- Batch job tables:
  - `batch_solve_jobs`
  - `batch_solve_items`
- Batch API:
  - `POST /batch-solve`
  - `GET /batch-solve`
  - `GET /batch-solve/{batch_id}`
  - `GET /batch-solve/{batch_id}/items`
  - `POST /batch-solve/{batch_id}/run`
- Batch runner:
  - loads saved spots from the spot library
  - loads solver settings from a saved config version
  - runs the active solver adapter
  - writes `solution_records`
  - tracks queued/running/done/failed/skipped counts
- Duplicate protection:
  - `skip_existing=true` skips spots that already have a done solution for the same config
- Basic UI panel:
  - create a batch from saved library spots
  - run the next 5 queued items
  - view progress counters
- CLI helper:
  - `scripts/run_batch_solve.ps1`

## Why It Exists

Manual solving is useful for debugging one spot. Batch solving is for building a knowledge base:

- solve many flops for one range/tree config
- rerun failed items after solver fixes
- avoid recomputing already solved spots
- track which spots are ready for training UI

## Current Limits

- Runner is synchronous per request.
- No background worker process yet.
- No scheduler, priority queue, pause/resume, or progress streaming.
- UI creates a batch from currently saved solution spots, not from an advanced spot generator.
- Real solver speed depends on the configured TexasSolver binary or Docker wrapper.

## Next Logical Step

Phase 17 should turn this into a real worker loop:

- background worker command/service
- progress polling or streaming
- batch item filters
- retry controls
- generated spot packs, not only manually saved spots
