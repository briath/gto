# Phase 58: Candidate Failure Retry

Goal: inspect and recover failed items in promoted candidate builds.

## Endpoints

- `GET /knowledge-base/branch-candidates/{candidate_id}/failures`
- `POST /knowledge-base/branch-candidates/{candidate_id}/retry-failed`

## Failure Recommendations

- `no_failures`: no failed batch items.
- `retry_failed`: failed items exist and attempts are still low.
- `inspect_solver_config`: at least one failed item has 3 or more attempts.
- `rebuild_candidate`: many failed items exist, so candidate parameters may be wrong.

## Retry Flow

`retry-failed` accepts:

```json
{
  "run_after_retry": false,
  "max_items": 5
}
```

When `run_after_retry=true`, the endpoint requeues failed items and immediately runs a small chunk.

## UI Flow

Candidate workflow now supports:

1. `Inspect failures`;
2. inspect failed spot, board, hero cards, attempts, and error;
3. `Retry failed`;
4. `Retry and run chunk`.

This prevents failed candidate builds from becoming dead ends.
