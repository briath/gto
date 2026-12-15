from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.core.parallel_colab_plan import release_parallel_colab_plan
from app.db.session import SessionLocal, init_db


def main() -> int:
    parser = argparse.ArgumentParser(description="Release unfinished reservations from a parallel Colab plan.")
    parser.add_argument("--plan", required=True)
    parser.add_argument("--directory", default="remote_io")
    args = parser.parse_args()

    init_db()
    with SessionLocal() as db:
        payload = release_parallel_colab_plan(db, ROOT / args.directory, ROOT / args.plan)
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
