# Phase 70 - Audit Approval Detail Diff

Phase 70 makes audit approvals explain whether the candidate queue is still the same queue that was approved.

## Why This Matters

Bulk candidate actions are only safe when the queue has not changed since audit. Before this phase the API could reject a stale token, but the UI did not clearly show what changed. Now approval detail has a stored audit snapshot and a current-vs-approved diff.

## Implemented

- Audit approvals persist `queue_snapshot_json`.
- The snapshot stores candidate id, readiness, recommended action, preset, promoted build id, updated timestamp, estimated spots, and warnings.
- Approval detail recalculates the current queue using the original config/include/limit parameters.
- Approval detail returns:
  - `queue_changed`;
  - `current_queue_fingerprint`;
  - `queue_diff`.
- Diff item change types:
  - `unchanged`;
  - `added`;
  - `removed`;
  - `readiness_changed`;
  - `updated`;
  - `build_changed`.
- Legacy approvals without snapshot still return a limited candidate-presence diff.
- Candidate Plan Queue UI shows queue change status and the first diff rows in approval detail.

## Operational Meaning

If `queue_changed=false`, the approval still describes the current queue.

If `queue_changed=true`, the approval detail explains why:

- new candidate entered the queue;
- candidate disappeared from the queue;
- readiness changed;
- promoted build changed;
- saved promotion plan/timestamp changed.

Dangerous bulk actions still rely on fingerprint validation. The diff is a human-readable explanation layer, not a replacement for validation.

## Still Not Supported

- Dedicated approval detail page route.
- Rich visual side-by-side diff table.
- User identity and actor attribution.
- Exportable audit approval reports.
