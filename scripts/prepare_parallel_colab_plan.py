from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.core.parallel_colab_plan import prepare_parallel_colab_plan
from app.db.session import SessionLocal, init_db


def main() -> int:
    parser = argparse.ArgumentParser(description="Reserve several non-overlapping revision-guarded Colab solver lanes.")
    parser.add_argument("--plan-id", required=True)
    parser.add_argument("--lanes", type=int, default=3)
    parser.add_argument("--hours", type=float, default=6.0)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--seconds-per-item", type=float, default=128.0)
    parser.add_argument("--utilization", type=float, default=0.9)
    parser.add_argument("--lease-minutes", type=int, default=720)
    parser.add_argument("--batch-id", type=int, action="append", default=None)
    parser.add_argument("--directory", default="remote_io")
    args = parser.parse_args()

    init_db()
    with SessionLocal() as db:
        payload = prepare_parallel_colab_plan(
            db,
            ROOT / args.directory,
            plan_id=args.plan_id,
            lane_count=args.lanes,
            hours=args.hours,
            workers=args.workers,
            seconds_per_item=args.seconds_per_item,
            utilization=args.utilization,
            lease_minutes=args.lease_minutes,
            batch_ids=args.batch_id,
        )
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
