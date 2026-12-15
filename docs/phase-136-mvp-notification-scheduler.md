# Phase 136 - MVP Notification Scheduler

Phase 136 makes MVP alert notifications automatable.

## Why This Phase Exists

Phase 135 added a notification queue, but the operator still had to click `Build notifications`. A solving pipeline should not wait for a manual click before critical worker or run-job problems become visible in the notification queue.

## Implemented

- New `mvp_notification_scheduler_state` table.
- Scheduler state fields:
  - scheduler id;
  - status;
  - last started/finished/heartbeat timestamps;
  - last created/skipped notification counts;
  - last error;
  - interval seconds;
  - metadata JSON.
- Scheduler service in `apps/api/app/core/mvp_notification_scheduler.py`.
- API endpoints:
  - `GET /mvp/workers/notifications/scheduler`;
  - `POST /mvp/workers/notifications/scheduler/run-once`;
  - `POST /mvp/workers/notifications/scheduler/stop`.
- CLI script:
  - `scripts/run_mvp_notification_scheduler.py`.
- CLI modes:
  - one-shot run;
  - loop mode with `--loop`;
  - bounded loop with `--max-runs`.
- Dashboard scheduler controls:
  - status display;
  - run scheduler once;
  - stop scheduler.
- Focused tests in `apps/api/tests/test_phase136_mvp_notification_scheduler.py`.

## Notes

`stop` is cooperative. It marks scheduler state as stopped; a loop checks this state before the next run.

## Still Not Supported

- In-process FastAPI background scheduler.
- OS service installation.
- Telegram/email/Slack delivery.
- Browser push notifications.
- Notification retry worker.
