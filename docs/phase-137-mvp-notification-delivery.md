# Phase 137 - MVP Notification Delivery

Phase 137 adds a delivery layer for MVP alert notifications.

## Why This Phase Exists

Phase 135 creates notification queue rows and Phase 136 can build them automatically. Phase 137 separates delivery from queue creation so future channels can be added without changing alert policy or scheduler logic.

## Implemented

- Delivery service in `apps/api/app/core/mvp_notification_delivery.py`.
- Supported MVP channels:
  - `dashboard`;
  - `log`.
- Delivery behavior:
  - queued `dashboard` notifications are marked `sent`;
  - queued `log` notifications are printed and marked `sent`;
  - unsupported channels are marked `skipped`;
  - exceptions are marked `failed`.
- API endpoints:
  - `POST /mvp/workers/notifications/deliver`;
  - `POST /mvp/workers/notifications/{notification_id}/deliver`.
- CLI script:
  - `scripts/run_mvp_notification_delivery.py`.
- Dashboard delivery controls:
  - `Deliver queued`;
  - per-notification `Deliver`;
  - last delivery counters.
- Focused tests in `apps/api/tests/test_phase137_mvp_notification_delivery.py`.

## Pipeline

```text
alert -> alert state/event -> notification queue -> delivery adapter -> sent/skipped/failed
```

## Still Not Supported

- Telegram delivery.
- Slack delivery.
- Email delivery.
- Browser push notifications.
- Delivery retry worker.
