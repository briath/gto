# Phase 138 - MVP Notification Retry

Phase 138 adds retry and dead-letter metadata for failed MVP alert notifications.

## Why This Phase Exists

Delivery channels can fail temporarily. Notifications should not disappear after one failed delivery attempt, and they also should not retry forever.

## Implemented

- Retry fields on `mvp_alert_notifications`:
  - `attempt_count`;
  - `max_attempts`;
  - `next_retry_at`;
  - `last_attempt_at`;
  - `dead_letter_at`.
- Failed notifications now receive retry backoff:
  - attempt 1: retry after 60 seconds;
  - attempt 2: retry after 300 seconds;
  - attempt 3: dead-letter.
- Sent/skipped notifications clear retry scheduling.
- Retryable notification selection.
- Retry service in `apps/api/app/core/mvp_notification_retry.py`.
- API endpoints:
  - `GET /mvp/workers/notifications/retryable`;
  - `POST /mvp/workers/notifications/retry-failed`.
- CLI script:
  - `scripts/run_mvp_notification_retry.py`.
- Dashboard shows attempts, next retry, dead-letter marker, and `Retry failed`.
- Focused tests in `apps/api/tests/test_phase138_mvp_notification_retry.py`.

## State Flow

```text
queued -> sent
queued -> skipped
queued -> failed -> retryable -> queued -> sent
queued -> failed -> dead-letter
```

## Still Not Supported

- Automatic retry worker service.
- Per-channel retry policies.
- Manual dead-letter replay from dashboard.
- External delivery channels such as Telegram, Slack, and email.
