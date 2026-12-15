# Phase 141 - MVP Telegram Action Buttons

Phase 141 turns Telegram MVP alert notifications into actionable messages.

## Goal

Allow an operator to react to a critical MVP alert directly from Telegram instead of opening the dashboard first.

## What Was Added

- Telegram inline keyboard for alert notifications.
- Callback payload format:
  - `mvp_alert:ack:<alert_id>`
  - `mvp_alert:assign:<alert_id>`
  - `mvp_alert:snooze:<alert_id>:30`
  - `mvp_alert:resolve:<alert_id>`
- Telegram webhook endpoint:

```text
POST /integrations/telegram/webhook
```

- Callback handler for:
  - acknowledge alert;
  - assign alert to Telegram actor;
  - snooze alert;
  - resolve alert.
- Telegram callback confirmation through `answerCallbackQuery`.
- Optional webhook secret validation through `TELEGRAM_WEBHOOK_SECRET`.
- CLI smoke helper:

```bash
python scripts/smoke_telegram_webhook.py --action snooze --alert-id demo-alert --minutes 30
```

## Runtime Configuration

Telegram delivery still uses the phase 140 variables:

```bash
TELEGRAM_ENABLED=true
TELEGRAM_BOT_TOKEN=123456:bot-token
TELEGRAM_CHAT_ID=123456789
TELEGRAM_TIMEOUT_SECONDS=10
```

Webhook protection can be enabled with:

```bash
TELEGRAM_WEBHOOK_SECRET=long-random-secret
```

When the secret is configured, Telegram must send it in:

```text
X-Telegram-Bot-Api-Secret-Token
```

## Dashboard Link

If `MVP_DASHBOARD_URL` is set, Telegram messages include a `Dashboard` URL button.

```bash
MVP_DASHBOARD_URL=https://your-host/kb/mvp-dashboard
```

## How To Set Telegram Webhook

Use Telegram Bot API with your public backend URL:

```bash
curl -X POST "https://api.telegram.org/bot$TELEGRAM_BOT_TOKEN/setWebhook" \
  -d "url=https://your-host/integrations/telegram/webhook" \
  -d "secret_token=$TELEGRAM_WEBHOOK_SECRET"
```

## Safety Notes

- Unknown actions are rejected and do not mutate alert state.
- Missing alerts return a handled failure and do not create new alert state.
- Telegram actors are recorded as `telegram:<username>` or `telegram:<id>`.
- All alert mutations go through the existing alert repository functions, so audit events are preserved.

## Still Not Supported

- Per-user Telegram identity mapping to app accounts.
- Role-based permission checks for Telegram actions.
- Editing the original Telegram message after action.
- Slash commands.
- Automatic webhook registration from the app.
