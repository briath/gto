# Phase 64: Candidate Plan Queue Bulk Actions

Goal: let an operator process several ready candidate plans at once while keeping the workflow bounded and reversible.

## Endpoint

```http
POST /knowledge-base/branch-candidate-plan-queue/bulk-action
```

Example:

```json
{
  "config_id": "solver-config-id",
  "action": "preview_ready",
  "limit": 3,
  "include_promoted": false,
  "stop_on_error": true
}
```

## Supported Actions

- `preview_ready`: dry-run for the first ready candidates.
- `promote_ready`: promotes the first ready candidates using their saved plans.
- `run_promoted_smoke`: runs smoke mode for promoted candidate builds.

The limit is capped at 25. Use small limits first.

## Safe Workflow

1. Load the candidate plan queue.
2. Run `preview_ready`.
3. Review planned candidates.
4. Run `promote_ready` with a small limit.
5. Reload queue with promoted candidates.
6. Run `run_promoted_smoke`.
7. Inspect readiness and failures before larger chunks.

## Result Shape

Each candidate result reports:

- candidate;
- action;
- status: `planned`, `done`, `skipped`, or `failed`;
- build id when available;
- message;
- warnings.

## Why This Matters

Bulk actions are the first semi-automatic base-growth workflow. They reduce repetitive clicking but still avoid dangerous operations such as bulk full solve, broad expansion, or auto-activation.
