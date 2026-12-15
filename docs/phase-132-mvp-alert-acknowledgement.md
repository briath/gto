# Phase 132 - MVP Alert Acknowledgement

Phase 132 turns MVP worker alerts into an operator workflow instead of a read-only warning list.

## Why This Phase Exists

Phase 131 can detect operational problems, but the same alert keeps appearing even after the operator has seen it. For a real batch-solving pipeline this creates noise. Phase 132 stores the operator response separately from the dynamic alert itself.

## Implemented

- New `mvp_worker_alert_states` table.
- Alert state statuses:
  - `open`;
  - `acknowledged`;
  - `snoozed`;
  - `resolved`.
- Backend repository functions for:
  - acknowledge;
  - snooze;
  - unsnooze;
  - resolve;
  - loading alert states for dynamic alerts.
- Dynamic alert builder now merges alert state into each alert.
- `GET /mvp/workers/alerts` supports `include_snoozed`.
- Action endpoints:
  - `POST /mvp/workers/alerts/{alert_id}/acknowledge`;
  - `POST /mvp/workers/alerts/{alert_id}/snooze`;
  - `POST /mvp/workers/alerts/{alert_id}/unsnooze`;
  - `POST /mvp/workers/alerts/{alert_id}/resolve`.
- Dashboard alert actions:
  - `Acknowledge`;
  - `Snooze 15m`;
  - `Snooze 1h`;
  - `Unsnooze`;
  - `Resolve`;
  - `Show snoozed`.
- Focused tests in `apps/api/tests/test_phase132_mvp_alert_acknowledgement.py`.

## State Semantics

Alerts are still calculated dynamically from workers and run jobs. The new table only stores the operator response to a stable `alert_id`.

- `acknowledged` keeps the alert visible, but marks it as seen.
- `snoozed` hides the alert until `snoozed_until`, unless `include_snoozed=true`.
- Expired snoozes are treated as `open` at response time.
- `resolved` hides the alert by default.

## Still Not Supported

- Alert history/audit event stream.
- Browser notifications.
- Per-user alert preferences.
- Alert assignment to an operator.
- Websocket push delivery.
