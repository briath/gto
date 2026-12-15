from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.core.adaptive_parallel_colab_plan import prepare_adaptive_parallel_colab_plan
from app.db.session import SessionLocal, init_db


def main() -> int:
    parser = argparse.ArgumentParser(description="Reserve a revision-guarded Colab plan sized from archived solver performance.")
    parser.add_argument("--plan-id", required=True)
    parser.add_argument("--lanes", type=int, default=4)
    parser.add_argument("--hours", type=float, default=2.0)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--utilization", type=float, default=0.85)
    parser.add_argument("--fallback-seconds-per-item", type=float, default=150.0)
    parser.add_argument("--lease-minutes", type=int, default=360)
    parser.add_argument("--batch-id", type=int, action="append", default=None)
    parser.add_argument("--directory", default="remote_io")
    parser.add_argument("--archive-dir", default="remote_io/archive")
    args = parser.parse_args()

    init_db()
    with SessionLocal() as db:
        payload = prepare_adaptive_parallel_colab_plan(
            db,
            directory=ROOT / args.directory,
            archive_dir=ROOT / args.archive_dir,
            plan_id=args.plan_id,
            lane_count=args.lanes,
            hours=args.hours,
            workers=args.workers,
            utilization=args.utilization,
            fallback_seconds_per_item=args.fallback_seconds_per_item,
            lease_minutes=args.lease_minutes,
            batch_ids=args.batch_id,
        )
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
