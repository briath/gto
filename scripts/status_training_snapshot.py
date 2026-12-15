from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.core.training_snapshot_status import build_training_snapshot_status
from app.db.session import SessionLocal, init_db


def main() -> int:
    parser = argparse.ArgumentParser(description="Compare the exported exact-solver training snapshot with PostgreSQL.")
    parser.add_argument("--manifest", default="datasets/solver_training/texas_solver_validated.manifest.json")
    args = parser.parse_args()
    init_db()
    with SessionLocal() as db:
        report = build_training_snapshot_status(db, ROOT / args.manifest)
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
