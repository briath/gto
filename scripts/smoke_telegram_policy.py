from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.core.telegram_alert_actions import authorize_telegram_alert_action


def main() -> int:
    parser = argparse.ArgumentParser(description="Check Telegram MVP alert action policy.")
    parser.add_argument("--user-id", required=True)
    parser.add_argument("--action", choices=["ack", "assign", "snooze", "resolve"], default="ack")
    args = parser.parse_args()

    auth = authorize_telegram_alert_action(args.user_id, args.action)
    print(json.dumps({"allowed": auth.allowed, "reason": auth.reason, "role": auth.role}, indent=2))
    return 0 if auth.allowed else 2


if __name__ == "__main__":
    raise SystemExit(main())
