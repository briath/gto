# Phase 65: Candidate Plan Queue Audit

Goal: add a safety gate before candidate plan queue bulk actions.

## Endpoint

```http
POST /knowledge-base/branch-candidate-plan-queue/audit
```

Example:

```json
{
  "config_id": "solver-config-id",
  "intended_action": "promote_ready",
  "include_promoted": false,
  "include_rejected": false,
  "limit": 25
}
```

## Checks

- `has_target_items`: confirms the queue has items for the intended action.
- `no_blocked_candidates`: reports blocked candidates in the current queue.
- `no_rejected_included`: blocks audit when rejected candidates are included.
- `no_duplicate_branch_shapes`: warns about duplicate branch shapes.
- `bulk_limit_safe`: warns when non-preview bulk limit is high.
- `promoted_conflicts`: blocks ready candidates that already have promoted builds.
- `saved_plan_present`: blocks target candidates without saved plans.

## Status

- `ok`: bulk action is safe to run.
- `warning`: bulk action can run, but warnings should be reviewed first.
- `blocked`: bulk action should not run until candidate plan issues are fixed.

## Recommended Workflow

1. Load candidate plan queue.
2. Select intended bulk action.
3. Run queue audit.
4. Fix blocked checks.
5. Run `preview_ready`.
6. Run `promote_ready` with a small limit.
7. Audit `run_promoted_smoke`.
8. Run promoted smoke and inspect failures/readiness.

## Audit Trail

Each audit records `candidate_plan_queue_audit` in KB events with status, intended action, queue counts, and check statuses.
