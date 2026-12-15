# Phase 133 - MVP Alert Audit Log

Phase 133 adds an audit trail for MVP worker alert actions.

## Why This Phase Exists

Phase 132 stores the current state of an alert, but it does not explain how the alert got there. A real operator workflow needs history: who acknowledged an alert, who snoozed it, why it was resolved, and what happened before a later worker failure.

## Implemented

- New `mvp_worker_alert_events` table.
- Audit events for:
  - `acknowledged`;
  - `snoozed`;
  - `unsnoozed`;
  - `resolved`.
- Each event stores:
  - `alert_id`;
  - actor;
  - note;
  - previous status;
  - next status;
  - snooze expiry when applicable;
  - metadata JSON;
  - creation time.
- Existing alert action repository functions now create audit events together with state updates.
- API endpoint `GET /mvp/workers/alerts/{alert_id}/events`.
- API endpoint `GET /mvp/workers/alert-events`.
- Global alert event filters:
  - `limit`;
  - `alert_id`;
  - `event_type`;
  - `actor`.
- Dashboard shows recent alert actions.
- Dashboard can open per-alert history from the `History` button.
- Focused tests in `apps/api/tests/test_phase133_mvp_alert_audit_log.py`.

## State vs Event

Alert state is the current operator-visible status of an alert.

Alert events are the append-only history of actions that changed that state.

This means the dashboard can stay compact while diagnostics can still answer what happened earlier.

## Still Not Supported

- Dedicated full-page operator audit console.
- Alert event retention controls.
- Alert assignment to a named operator.
- Browser notifications.
- Websocket push delivery for alert events.
