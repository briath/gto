from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.core.mass_fill_control import assert_mass_fill_database_url, build_mass_fill_report
from app.core.post_fill_training_refresh import run_training_refresh
from app.db.session import DATABASE_URL, SessionLocal, init_db


def main() -> int:
    parser = argparse.ArgumentParser(description="Refresh the offline approximate-model experiment after exact fill completion.")
    parser.add_argument("--manifest", default="config/kb_seed/mass_fill_plan.json")
    parser.add_argument("--force", action="store_true", help="Run on a partial exact library for an explicit experiment.")
    args = parser.parse_args()

    assert_mass_fill_database_url(DATABASE_URL)
    manifest = json.loads((ROOT / args.manifest).read_text(encoding="utf-8"))
    configs = [str(ROOT / path) for path in manifest["configs"]]
    init_db()
    with SessionLocal() as db:
        fill = build_mass_fill_report(db, ROOT, configs)
    if not fill["plan"]["all_complete"] and not args.force:
        print(json.dumps({"status": "blocked_incomplete_fill", "fill": fill["totals"]}, indent=2))
        return 2

    report = run_training_refresh(ROOT)
    report["fill"] = fill["totals"]
    print(json.dumps(report, indent=2))
    return 0 if report["status"] == "completed_offline" else 1


if __name__ == "__main__":
    raise SystemExit(main())
