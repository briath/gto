# Phase 118 - One-Click MVP Solve Flow

Goal: make MVP database growth possible from one guided dashboard action.

## Implemented

- Backend endpoint `POST /mvp/solve-next`.
- The endpoint combines:
  - missing MVP cell selection;
  - spot pack and batch creation;
  - first chunk solve run;
  - coverage before/after summary.
- Dry-run mode for safe preview without database writes.
- Request limits keep one-click execution bounded:
  - `max_cells` up to 50;
  - `boards_per_cell` up to 20;
  - `hands_per_cell` up to 20;
  - `max_items` up to 25.
- MVP Dashboard now has a "quick fill" panel that can preview or create-and-run one chunk.
- Successful one-click runs auto-fill the manual batch runner with the created batch id.

## Why

Before this phase the user had to create a missing batch, copy or notice its id, then run a chunk separately. The new flow keeps the advanced controls but gives the main MVP workflow a single safe action.

## Safety Model

- Missing solver config returns `404`.
- `dry_run=true` creates no batch and does not run solver work.
- If no missing spots can be generated, the response returns warnings and no batch.
- The endpoint only runs one bounded chunk; it is not a continuous worker.

## Limitations

- It still depends on the selected solver config quality.
- Demo/fake configs remain pipeline-only and are not enough for a real GTO-like MVP.
- No WebSocket progress streaming yet.
- No automatic primary build activation after enough coverage is solved.

## Next Step

Add a job/progress layer so the dashboard can run repeated chunks safely and display live solving progress.
