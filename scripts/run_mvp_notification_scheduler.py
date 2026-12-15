from __future__ import annotations

import argparse
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.core.mvp_notification_scheduler import run_notification_scheduler_loop, run_notification_scheduler_once
from app.db.session import SessionLocal, init_db


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the MVP alert notification scheduler.")
    parser.add_argument("--scheduler-id", default="dashboard-scheduler")
    parser.add_argument("--recipient", default="dashboard")
    parser.add_argument("--channel", default="dashboard", choices=["dashboard", "log", "telegram"])
    parser.add_argument("--interval-seconds", type=int, default=30)
    parser.add_argument("--limit", type=int, default=50)
    parser.add_argument("--loop", action="store_true")
    parser.add_argument("--max-runs", type=int, default=0)
    args = parser.parse_args()

    init_db()
    if args.loop:
        runs = run_notification_scheduler_loop(
            SessionLocal,
            scheduler_id=args.scheduler_id,
            recipient=args.recipient,
            channel=args.channel,
            limit=args.limit,
            interval_seconds=args.interval_seconds,
            max_runs=args.max_runs,
        )
        print(f"notification scheduler completed runs={runs}")
        return 0

    with SessionLocal() as db:
        state, notifications, skipped_count = run_notification_scheduler_once(
            db,
            scheduler_id=args.scheduler_id,
            recipient=args.recipient,
            channel=args.channel,
            limit=args.limit,
            interval_seconds=args.interval_seconds,
        )
        print(
            "notification scheduler run_once "
            f"status={state.status} created={len(notifications)} skipped={skipped_count}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
