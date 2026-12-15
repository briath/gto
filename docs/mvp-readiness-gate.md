# MVP Readiness Gate

Use the MVP gate as the main status endpoint for the first GTO-like MVP.

```text
GET /mvp/gate
```

## Response

Important fields:

- `status`: `ready`, `warning`, or `blocked`.
- `score`: 0-100 readiness score.
- `can_use_for_study`: whether the current data is usable for limited study.
- `can_label_as_gto_like_mvp`: whether the app can be described as a small GTO-like MVP.
- `coverage_percent`: covered MVP cells.
- `exact_ready_percent`: validated EV-backed real-solver MVP cells.
- `checks`: detailed gate checks.
- `blocking_reasons`: why the gate is blocked.
- `warnings`: non-blocking risks.
- `next_actions`: what to do next.

## Recommended Usage

1. Run `/mvp/gate`.
2. If `blocked`, handle `blocking_reasons` first.
3. If `warning`, follow `next_actions`.
4. If `ready`, use `/decision/advice` for in-scope spots and trust exact `source=library` answers.

## Common Fixes

- No coverage: create a missing MVP batch.
- No exact-ready data: run MVP chunks with a real solver and validate EV output.
- Fake-only data: switch to a real solver config.
- Batch backlog: continue chunk runs or inspect failed items.
- No primary build: activate a validated build after enough coverage exists.
