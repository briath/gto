from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.core.remote_solver_bundle import import_remote_solver_results
from app.db.session import SessionLocal, init_db


def main() -> int:
    parser = argparse.ArgumentParser(description="Import offline remote-solver results into the persistent database.")
    parser.add_argument("--input", required=True)
    args = parser.parse_args()

    init_db()
    with SessionLocal() as db:
        payload = import_remote_solver_results(db, Path(args.input))
    print(json.dumps(payload, indent=2))
    return 1 if payload["failed_count"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
