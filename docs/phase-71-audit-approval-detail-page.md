# Phase 71 - Audit Approval Detail Page

Phase 71 adds a dedicated UI page for investigating candidate plan queue audit approvals.

## Route

```text
/kb/audit-approvals/:token
```

The page uses the existing API endpoint:

```http
GET /knowledge-base/branch-candidate-plan-queue/audit-approvals/{token}
```

## Why This Matters

Audit approvals are safety gates for dangerous bulk actions. The inline `Inspect` preview is useful, but operators need a larger investigation view when an approval is expired, used, stale, or connected to a failed bulk workflow.

## Implemented

- Lightweight frontend route selection in `App.tsx`.
- Dedicated `AuditApprovalDetailPage`.
- Direct links from the Candidate Plan Queue approval history.
- Summary block with:
  - token;
  - status;
  - intended action;
  - config id;
  - active/used/expired flags;
  - include flags;
  - timestamps;
  - audit/current queue fingerprints;
  - audit check distribution.
- Human-readable usability verdict:
  - usable;
  - already used;
  - expired;
  - inactive;
  - blocked;
  - queue changed.
- Queue diff table with filters:
  - all;
  - changed only;
  - added;
  - removed;
  - readiness changed;
  - updated;
  - build changed;
  - unchanged.
- Candidate/build summary blocks.
- Related event timeline.
- Loading, not-found, and API error states.

## How To Use

1. Open Candidate Plan Queue.
2. Load audit approval history.
3. Click `Open detail` on an approval.
4. Read the usability verdict first.
5. If `queue_changed=true`, inspect the Queue Diff table and run a fresh audit before dangerous bulk actions.
6. Use Event Timeline to reconstruct which audit and bulk events touched the approval.

## Still Not Supported

- `react-router` based navigation.
- Candidate/build detail links from the page.
- Exportable audit report.
- User attribution for who created or consumed the approval.
