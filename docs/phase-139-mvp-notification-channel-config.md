# Phase 139 - MVP Notification Channel Config

Phase 139 makes notification delivery channels configurable.

## Why This Phase Exists

Before external delivery channels such as Telegram, Slack, email, or browser push, the system needs channel policy: enabled state, severity filtering, max deliveries per run, dry-run mode, and retry settings.

## Implemented

- New `mvp_notification_channel_configs` table.
- Config key:
  - `channel`;
  - `recipient`.
- Config fields:
  - enabled;
  - minimum severity;
  - max per run;
  - max attempts;
  - backoff seconds;
  - dry run;
  - metadata JSON.
- Repository helpers for get/create, list, and update.
- API endpoints:
  - `GET /mvp/workers/notifications/channel-configs`;
  - `GET /mvp/workers/notifications/channel-configs/{channel}/{recipient}`;
  - `PUT /mvp/workers/notifications/channel-configs/{channel}/{recipient}`.
- Delivery now respects:
  - disabled configs;
  - minimum severity;
  - dry-run mode;
  - max per run.
- Failure retry uses config `max_attempts` and backoff schedule.
- Dashboard channel config controls for the dashboard recipient.
- Focused tests in `apps/api/tests/test_phase139_mvp_notification_channel_config.py`.

## Relationship To Notification Pipeline

```text
notification policy creates queue
channel config limits delivery
retry uses channel config for attempts/backoff
delivery marks sent/skipped/failed
```

## Still Not Supported

- Full notification settings admin page.
- Per-user auth-backed recipients.
- External channels such as Telegram, Slack, email, and browser push.
- Per-channel rate-limit windows.
