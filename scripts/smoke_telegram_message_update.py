from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.core.telegram_alert_actions import (
    TelegramAlertActionResult,
    build_telegram_action_state_reply_markup,
    format_telegram_alert_action_state_message,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Preview Telegram MVP alert message update payload.")
    parser.add_argument("--alert-id", default="demo-alert")
    parser.add_argument("--action", choices=["ack", "assign", "snooze", "resolve"], default="ack")
    parser.add_argument("--status", default="acknowledged")
    parser.add_argument("--actor", default="telegram:12345")
    parser.add_argument("--role", default="allowed")
    args = parser.parse_args()

    result = TelegramAlertActionResult(
        ok=True,
        action=args.action,
        alert_id=args.alert_id,
        actor=args.actor,
        role=args.role,
        status=args.status,
        message="Preview action result.",
    )
    payload = {
        "chat_id": "preview-chat",
        "message_id": 100,
        "text": format_telegram_alert_action_state_message(result),
        "parse_mode": "HTML",
        "reply_markup": build_telegram_action_state_reply_markup(),
    }
    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
