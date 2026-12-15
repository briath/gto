from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path
from typing import Optional


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.core.mvp_notification_delivery import deliver_queued_mvp_notifications
from app.db.session import SessionLocal, init_db


def _run_once(limit: int, channel: Optional[str]) -> None:
    with SessionLocal() as db:
        result = deliver_queued_mvp_notifications(db, limit=limit, channel=channel)
        print(
            "notification delivery "
            f"processed={result.processed_count} sent={result.sent_count} "
            f"skipped={result.skipped_count} failed={result.failed_count}"
        )


def main() -> int:
    parser = argparse.ArgumentParser(description="Deliver queued MVP alert notifications.")
    parser.add_argument("--limit", type=int, default=20)
    parser.add_argument("--channel", choices=["dashboard", "log", "telegram"], default=None)
    parser.add_argument("--loop", action="store_true")
    parser.add_argument("--interval-seconds", type=int, default=15)
    parser.add_argument("--max-runs", type=int, default=0)
    args = parser.parse_args()

    init_db()
    if not args.loop:
        _run_once(args.limit, args.channel)
        return 0

    runs = 0
    while True:
        _run_once(args.limit, args.channel)
        runs += 1
        if args.max_runs and runs >= args.max_runs:
            return 0
        time.sleep(max(1, int(args.interval_seconds)))


if __name__ == "__main__":
    raise SystemExit(main())
