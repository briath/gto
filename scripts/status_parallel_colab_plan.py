from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.core.parallel_colab_plan import status_parallel_colab_plan
from app.db.session import SessionLocal, init_db


def main() -> int:
    parser = argparse.ArgumentParser(description="Show reservation and downloaded-result status for a parallel Colab plan.")
    parser.add_argument("--plan", required=True)
    parser.add_argument("--directory", default="remote_io")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    init_db()
    with SessionLocal() as db:
        payload = status_parallel_colab_plan(db, ROOT / args.directory, ROOT / args.plan)
    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        print(f"Parallel Colab plan: {payload['plan_id']} lanes={payload['lane_count']} downloaded={payload['downloaded_result_count']}")
        for lane in payload["lanes"]:
            print(
                f"{lane['lane_id']} state={lane['bundle_state']} tasks={lane['task_count']} "
                f"reserved={lane['reserved_count']} result_downloaded={lane['result_downloaded']}"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
