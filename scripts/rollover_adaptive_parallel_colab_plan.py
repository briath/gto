from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.core.adaptive_parallel_colab_rollover import rollover_adaptive_parallel_colab_plan
from app.db.session import SessionLocal, init_db


def main() -> int:
    parser = argparse.ArgumentParser(description="Import a completed Colab wave and reserve an adaptively sized next wave.")
    parser.add_argument("--plan", required=True)
    parser.add_argument("--next-plan-id", required=True)
    parser.add_argument("--directory", default="remote_io")
    parser.add_argument("--archive-dir", default="remote_io/archive")
    parser.add_argument("--lease-minutes", type=int, default=360)
    parser.add_argument("--batch-id", type=int, action="append", default=None)
    args = parser.parse_args()

    init_db()
    with SessionLocal() as db:
        payload = rollover_adaptive_parallel_colab_plan(
            db,
            directory=ROOT / args.directory,
            archive_dir=ROOT / args.archive_dir,
            current_plan_path=ROOT / args.plan,
            next_plan_id=args.next_plan_id,
            batch_ids=args.batch_id,
            lease_minutes=args.lease_minutes,
        )
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
