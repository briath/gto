from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.core.remote_bundle_audit import reclaim_expired_remote_solver_bundles
from app.db.session import SessionLocal, init_db


def main() -> int:
    parser = argparse.ArgumentParser(description="Return expired revision-guarded remote reservations to the persistent queue.")
    parser.add_argument("--directory", default="remote_io")
    parser.add_argument("--grace-minutes", type=int, default=15)
    args = parser.parse_args()

    init_db()
    with SessionLocal() as db:
        payload = reclaim_expired_remote_solver_bundles(
            db,
            ROOT / args.directory,
            grace_minutes=args.grace_minutes,
        )
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
