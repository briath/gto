# Phase 143 - MVP Telegram Message Updates

Phase 143 updates the original Telegram alert message after a successful inline action.

## Goal

Make Telegram alert cards reflect that an action has already been handled, who handled it, and what the new alert state is.

## What Was Added

- Telegram `editMessageText` helper for callback messages.
- Action state message formatter with:
  - alert id;
  - action;
  - status;
  - actor;
  - role;
  - timestamp;
  - result text.
- Webhook response diagnostics:
  - `message_updated`
  - `message_update_error`
- Successful callbacks attempt to update the original message.
- Forbidden, missing, and unknown callbacks do not edit the message.
- Edit failures do not roll back or break the alert action.
- CLI preview helper:

```bash
python scripts/smoke_telegram_message_update.py --alert-id demo-alert --action ack
```

## Runtime Configuration

Message updates use the same Telegram environment variables as delivery:

```bash
TELEGRAM_ENABLED=true
TELEGRAM_BOT_TOKEN=123456:bot-token
TELEGRAM_TIMEOUT_SECONDS=10
TELEGRAM_PARSE_MODE=HTML
```

If `MVP_DASHBOARD_URL` is set, the updated message keeps a single Dashboard button:

```bash
MVP_DASHBOARD_URL=https://your-host/kb/mvp-dashboard
```

## Behavior

On successful actions:

1. The alert state is changed through the existing repository workflow.
2. The callback query is answered.
3. The original Telegram message is edited.
4. The webhook returns whether message editing succeeded.

On forbidden or missing actions:

1. The callback query is answered.
2. The original message is not edited.
3. No alert state mutation happens for forbidden or missing alerts.

## Still Not Supported

- Smart per-action keyboards.
- Editing messages outside callback context.
- Storing Telegram chat/message ids in the database.
- Full alert snapshot reconstruction after callback.
- Localized Telegram message templates.
