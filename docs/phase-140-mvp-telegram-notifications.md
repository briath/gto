# Phase 140 - MVP Telegram Notifications

Phase 140 adds the first real external notification channel for MVP worker alerts: Telegram.

## Goal

Send queued MVP alert notifications to a Telegram chat while keeping the channel safe by default.

## What Was Added

- `telegram` is now a supported notification channel.
- Telegram channel configs are created with conservative defaults:
  - `enabled=false`
  - `dry_run=true`
  - `min_severity=critical`
  - `max_per_run=5`
- Delivery formats alert notifications into a compact Telegram message.
- Delivery uses Telegram Bot API `sendMessage` when the channel is enabled and not in dry-run.
- Scheduler, delivery, and retry CLI scripts accept `--channel telegram`.
- MVP Dashboard can switch notification config/actions between `dashboard`, `log`, and `telegram`.

## Runtime Configuration

Do not commit real Telegram secrets. Configure them through environment variables:

```bash
TELEGRAM_ENABLED=true
TELEGRAM_BOT_TOKEN=123456:bot-token
TELEGRAM_CHAT_ID=123456789
TELEGRAM_PARSE_MODE=HTML
TELEGRAM_TIMEOUT_SECONDS=10
```

`TELEGRAM_ENABLED` must be true-like: `1`, `true`, `yes`, or `on`.

## How To Use

1. Create a Telegram bot through BotFather.
2. Get the target chat id.
3. Set the environment variables above.
4. In MVP Dashboard, select channel `telegram`.
5. Enable the channel config and disable `dry run`.
6. Build notifications and run delivery:

```bash
python scripts/run_mvp_notification_scheduler.py --channel telegram --recipient telegram --limit 50
python scripts/run_mvp_notification_delivery.py --channel telegram --limit 20
python scripts/run_mvp_notification_retry.py --channel telegram --limit 20
```

## Safety Notes

- Default Telegram config cannot send real messages.
- Missing token/chat id fails the notification and records the delivery error.
- Dry-run marks a notification as sent with `error=dry_run` and does not call Telegram.
- The UI intentionally does not expose token fields.

## Still Not Supported

- Per-user Telegram recipients.
- Inline buttons for acknowledge/snooze/assign actions.
- Rich links back to a hosted dashboard.
- Telegram webhook ingestion.
- Channel-level rate-limit windows beyond `max_per_run`.
