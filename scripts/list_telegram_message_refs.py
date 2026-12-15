from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.db.repositories import list_mvp_telegram_message_refs
from app.db.session import SessionLocal, init_db


def main() -> int:
    parser = argparse.ArgumentParser(description="List stored Telegram MVP alert message refs.")
    parser.add_argument("--alert-id", default=None)
    parser.add_argument("--limit", type=int, default=20)
    args = parser.parse_args()

    init_db()
    with SessionLocal() as db:
        refs = list_mvp_telegram_message_refs(db, alert_id=args.alert_id, limit=args.limit)
        payload = [
            {
                "id": ref.id,
                "alert_id": ref.alert_id,
                "notification_id": ref.notification_id,
                "chat_id": ref.chat_id,
                "message_id": ref.message_id,
                "status": ref.status,
                "last_update_at": ref.last_update_at.isoformat() if ref.last_update_at else None,
                "last_update_error": ref.last_update_error,
            }
            for ref in refs
        ]
    print(json.dumps({"refs": payload, "total_count": len(payload)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
