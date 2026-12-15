from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.core.remote_bundle_audit import audit_remote_solver_directory
from app.db.session import SessionLocal, init_db


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit PokerBOT offline remote-solver bundles and leases.")
    parser.add_argument("--directory", default="remote_io")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    init_db()
    with SessionLocal() as db:
        report = audit_remote_solver_directory(db, ROOT / args.directory)
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(
            f"Remote bundles: total={report['bundle_count']} active={report['active_bundle_count']} "
            f"expired={report['expired_bundle_count']} incompatible={report['incompatible_artifact_count']} "
            f"results={report['ready_result_count']}"
        )
        for item in report["bundles"]:
            print(
                f"{item['bundle_id']} state={item['state']} tasks={item['task_count']} "
                f"reserved={item['reserved_count']} statuses={item['db_statuses']} lease={item['lease_expires_at']}"
            )
    return 1 if report["expired_bundle_count"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
