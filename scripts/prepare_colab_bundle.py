from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.core.colab_bundle_prepare import prepare_colab_bundle
from app.db.session import SessionLocal, init_db


def main() -> int:
    parser = argparse.ArgumentParser(description="Prepare a guarded Colab solver bundle from queued PostgreSQL work.")
    parser.add_argument("--batch-id", type=int, required=True)
    parser.add_argument("--output-name", required=True)
    parser.add_argument("--worker-id", required=True)
    parser.add_argument("--max-items", type=int, default=50)
    parser.add_argument("--lease-minutes", type=int, default=1440)
    parser.add_argument("--directory", default="remote_io")
    parser.add_argument("--allow-concurrent", action="store_true")
    args = parser.parse_args()

    init_db()
    try:
        with SessionLocal() as db:
            payload = prepare_colab_bundle(
                db,
                ROOT / args.directory,
                batch_id=args.batch_id,
                output_name=args.output_name,
                worker_id=args.worker_id,
                max_items=args.max_items,
                lease_minutes=args.lease_minutes,
                allow_concurrent=args.allow_concurrent,
            )
    except ValueError as exc:
        print(json.dumps({"status": "error", "error": str(exc)}, indent=2))
        return 1
    print(
        json.dumps(
            {
                "bundle_id": payload["bundle_id"],
                "task_count": payload["task_count"],
                "worker_id": payload["worker_id"],
                "lease_expires_at": payload["lease_expires_at"],
                "output": str(ROOT / args.directory / args.output_name),
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
