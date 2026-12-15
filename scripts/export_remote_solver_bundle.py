from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.core.remote_solver_bundle import export_remote_solver_bundle
from app.db.session import SessionLocal, init_db


def main() -> int:
    parser = argparse.ArgumentParser(description="Reserve queued spots and export an offline remote-solver bundle.")
    parser.add_argument("--batch-id", type=int, required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--max-items", type=int, default=100)
    parser.add_argument("--worker-id", default=None)
    parser.add_argument("--lease-minutes", type=int, default=240)
    args = parser.parse_args()

    init_db()
    with SessionLocal() as db:
        payload = export_remote_solver_bundle(
            db,
            args.batch_id,
            Path(args.output),
            max_items=args.max_items,
            worker_id=args.worker_id,
            lease_minutes=args.lease_minutes,
        )
    print(json.dumps({"bundle_id": payload["bundle_id"], "task_count": payload["task_count"], "output": args.output}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
