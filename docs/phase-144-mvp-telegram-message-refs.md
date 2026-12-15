# Phase 144 - MVP Telegram Message Refs

Phase 144 stores Telegram message references for MVP alert notifications.

## Goal

Keep a durable link between an MVP alert and the Telegram message that represents it.

This prepares the app to update Telegram cards later, even when the alert state changes outside Telegram callbacks.

## What Was Added

- Persistent table `mvp_telegram_message_refs`.
- Repository helpers to:
  - create or update refs;
  - list refs;
  - get a ref by id;
  - mark update success;
  - mark update failure.
- Telegram delivery stores refs from `sendMessage` responses.
- Telegram callback handling restores refs from `callback_query.message`.
- Helper to update a stored Telegram message ref through `editMessageText`.
- Diagnostic API:

```text
GET /integrations/telegram/message-refs?alert_id=<alert_id>&limit=50
```

- CLI:

```bash
python scripts/list_telegram_message_refs.py --alert-id <alert_id> --limit 20
```

## Stored Fields

Each ref stores:

- `alert_id`
- `notification_id`
- `chat_id`
- `message_id`
- `channel`
- `recipient`
- `status`
- `last_update_at`
- `last_update_error`
- metadata

## When Refs Are Created

Refs are created or updated in two paths:

1. After successful Telegram `sendMessage`, if Telegram returns `message_id` and `chat.id`.
2. During Telegram callback handling, if the callback contains `message.chat.id` and `message_id`.

## Still Not Supported

- Automatic Telegram refresh when dashboard actions change alert state.
- UI panel for refs.
- Cleanup/retention policy for old refs.
- Message updates across multiple chats after non-Telegram actions.
- Persisting full Telegram response payloads.
