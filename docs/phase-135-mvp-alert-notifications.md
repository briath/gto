# Phase 135 - MVP Alert Notifications

Phase 135 adds the first notification layer for MVP worker alerts.

## Why This Phase Exists

Alerts describe operational problems. Alert state describes what an operator has done with those problems. Alert events preserve the history. Notifications are the delivery queue: messages that should be shown or sent to someone.

## Implemented

- New `mvp_alert_notifications` table.
- Notification fields:
  - alert id;
  - notification type;
  - severity;
  - recipient;
  - channel;
  - status;
  - dedupe key;
  - message;
  - metadata JSON.
- MVP channels:
  - `dashboard`;
  - `log`.
- MVP statuses:
  - `queued`;
  - `sent`;
  - `failed`;
  - `skipped`.
- Notification policy service in `apps/api/app/core/mvp_alert_notifications.py`.
- Dedupe key format:
  - `{alert_id}:{notification_type}:{recipient}`.
- Notification creation rules for:
  - critical alerts;
  - alerts assigned to the recipient;
  - failed run jobs;
  - stale workers.
- API endpoints:
  - `GET /mvp/workers/notifications`;
  - `POST /mvp/workers/notifications/build`;
  - `POST /mvp/workers/notifications/{notification_id}/mark-sent`;
  - `POST /mvp/workers/notifications/{notification_id}/mark-skipped`.
- Dashboard notification panel with build, mark sent, and skip actions.
- Focused tests in `apps/api/tests/test_phase135_mvp_alert_notifications.py`.

## Still Not Supported

- Telegram/email/Slack delivery.
- Background scheduler for automatic notification builds.
- Browser push notifications.
- Per-user notification preferences.
- Notification retry worker.
