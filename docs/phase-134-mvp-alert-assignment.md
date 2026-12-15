# Phase 134 - MVP Alert Assignment

Phase 134 adds ownership to MVP worker alerts.

## Implemented

- Assignment fields on `mvp_worker_alert_states`:
  - `assigned_to`;
  - `assigned_at`;
  - `assigned_by`.
- Audit event types:
  - `assigned`;
  - `unassigned`.
- API endpoints:
  - `POST /mvp/workers/alerts/{alert_id}/assign`;
  - `POST /mvp/workers/alerts/{alert_id}/unassign`.
- Alert list filters:
  - `assigned_to`;
  - `only_unassigned`.
- Dashboard actions:
  - `Assign to me`;
  - `Unassign`;
  - `All / Unassigned / Mine` filter.
- Focused tests in `apps/api/tests/test_phase134_mvp_alert_assignment.py`.

## Notes

There is no auth layer yet. The dashboard currently uses the fixed operator id `dashboard`.

## Still Not Supported

- Real user accounts.
- Role-based alert ownership.
- Assignment notifications outside the dashboard.
