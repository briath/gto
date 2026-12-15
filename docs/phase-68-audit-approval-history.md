# Phase 68: Audit Approval History

Goal: make persistent candidate plan queue audit approvals visible through API and UI.

## Endpoint

```http
GET /knowledge-base/branch-candidate-plan-queue/audit-approvals
```

Query params:

- `limit`: 1-200, default 50.
- `status`: filter by audit status.
- `intended_action`: `preview_ready`, `promote_ready`, or `run_promoted_smoke`.
- `active_only`: only approvals that are not used, not expired, and can run bulk.

## Response

The response includes approval rows and counters:

- `active_count`;
- `used_count`;
- `expired_count`.

Each approval includes:

- token;
- action and config;
- include flags;
- limit;
- queue fingerprint;
- candidate ids;
- check statuses;
- `is_active`;
- `is_used`;
- `is_expired`;
- timestamps.

## UI Workflow

1. Open Candidate Plan Queue.
2. Click `Load audit approvals`.
3. Filter by action or active-only.
4. Inspect whether a token is active, used, or expired.
5. Use the history to understand why a bulk token is unavailable.

## Why This Matters

Bulk operations now have both safety and observability. Operators can trace which audit approval authorized a bulk action and whether the approval is still usable.
