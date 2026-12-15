# Phase 142 - MVP Telegram Identity Permissions

Phase 142 adds a minimal authorization layer for Telegram alert action buttons.

## Goal

Make Telegram callbacks safe by default. A valid webhook request is not enough: the Telegram user must also be allowed to perform the requested action.

## Environment Policy

```bash
TELEGRAM_ALLOWED_USER_IDS=12345,67890
TELEGRAM_ADMIN_USER_IDS=12345
TELEGRAM_ALLOW_ALL_ACTIONS=false
```

Roles:

- `allowed`: can run `ack`, `assign`, and `snooze`.
- `admin`: can run `ack`, `assign`, `snooze`, and `resolve`.
- `unknown`: cannot run alert actions.
- `allow_all`: development-only bypass when `TELEGRAM_ALLOW_ALL_ACTIONS=true`.

If no policy is configured, actions are denied by default.

## Actor Format

Alert audit events now use stable Telegram ids:

```text
telegram:<id>
```

If Telegram provides a username, it is recorded in the audit note:

```text
Telegram inline action by @username
```

## How To Check Policy

Use the CLI smoke helper:

```bash
python scripts/smoke_telegram_policy.py --user-id 12345 --action resolve
```

It prints:

- `allowed`
- `reason`
- `role`

The command exits with code `0` when allowed and `2` when denied.

## Relation To Webhook Secret

`TELEGRAM_WEBHOOK_SECRET` protects the webhook endpoint from unrelated callers. The phase 142 policy protects the alert action from unauthorized Telegram users.

Both should be enabled in production.

## Still Not Supported

- Telegram users stored in the database.
- Mapping Telegram users to app accounts.
- Role management UI.
- Per-alert-type permissions.
- Permission changes without process/env reload.
