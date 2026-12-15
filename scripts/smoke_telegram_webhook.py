from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.core.telegram_alert_actions import build_telegram_alert_callback, parse_telegram_alert_callback


def main() -> int:
    parser = argparse.ArgumentParser(description="Smoke-check Telegram MVP alert callback payloads.")
    parser.add_argument("--alert-id", default="mvp_alert_demo")
    parser.add_argument("--action", choices=["ack", "assign", "snooze", "resolve"], default="ack")
    parser.add_argument("--minutes", type=int, default=30)
    args = parser.parse_args()

    payload = build_telegram_alert_callback(args.action, args.alert_id, minutes=args.minutes)
    parsed = parse_telegram_alert_callback(payload)
    print(json.dumps({"payload": payload, "action": parsed.action, "alert_id": parsed.alert_id, "minutes": parsed.minutes}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
