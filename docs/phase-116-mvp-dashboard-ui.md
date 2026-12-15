# Phase 116: MVP Dashboard UI

Goal: expose the MVP readiness and solving workflow in the browser instead of requiring manual API calls.

## What Was Added

- New frontend route: `/kb/mvp-dashboard`.
- API client functions for:
  - `GET /mvp/gate`;
  - `GET /mvp/readiness`;
  - `GET /mvp/coverage`;
  - `POST /mvp/coverage/create-missing-batch`;
  - `GET /mvp/batch/{batch_id}/status`;
  - `POST /mvp/batch/{batch_id}/run-chunk`.
- TypeScript types for MVP gate, coverage, missing batch, batch status, and chunk run responses.
- MVP Dashboard page with:
  - gate status panel;
  - coverage summary;
  - top missing cells;
  - missing batch builder;
  - batch runner;
  - readiness details.
- Navigation link from the main analyzer page.

## How To Use

Open:

```text
/kb/mvp-dashboard
```

Recommended flow:

1. Check the MVP gate status.
2. Review coverage and missing cells.
3. Enter a solver `config_id`.
4. Run a dry-run batch preview.
5. Create the batch.
6. Use the batch id in the runner.
7. Run small chunks.
8. Refresh the dashboard and watch coverage/readiness change.

## Important

`ready` on the gate is stricter than "batch exists". A batch only means work is queued. MVP readiness improves only after solver output is saved as validated EV-backed real-solver solutions.
