# Phase 69: Audit Approval Detail

Goal: connect a persistent audit approval to the events and bulk actions that used it.

## Endpoint

```http
GET /knowledge-base/branch-candidate-plan-queue/audit-approvals/{token}
```

## Response

The detail response includes:

- approval;
- related KB events;
- bulk KB events;
- candidate ids;
- build ids;
- messages.

## Trace Sources

The API searches KB event metadata for:

- `approval_token`;
- `audit_token`;
- `approval_id`;
- `audit_approval_id`.

Metadata is parsed safely. Malformed event metadata is ignored for structured fields but the event can still appear in the related event list.

## UI Workflow

1. Load audit approval history.
2. Click `Inspect` on an approval.
3. Review status, candidates, builds, event counts, and messages.
4. Use the detail to understand what consumed a token or what bulk action touched.

## Why This Matters

Audit approval history shows token state. Approval detail explains the story behind that state: which audit happened, which bulk action used it, and which candidates/builds were affected.

## Next Step

Phase 70 extends this detail response with an audit-time queue snapshot and current-vs-approved queue diff.
