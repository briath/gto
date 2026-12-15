from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from sqlalchemy.exc import OperationalError


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.core.kb_runtime_health import build_kb_runtime_health
from app.db.session import DATABASE_URL, SessionLocal, init_db


def main() -> int:
    parser = argparse.ArgumentParser(description="Check PokerBOT knowledge-base runtime health.")
    parser.add_argument("--config", action="append", default=None, help="Seed config path. Can be repeated.")
    parser.add_argument("--json", action="store_true", help="Print JSON report.")
    parser.add_argument("--require-postgres", action="store_true", help="Fail unless runtime uses persistent Postgres.")
    parser.add_argument("--allow-failures", action="store_true", help="Report failed fill items without returning a non-zero exit code.")
    args = parser.parse_args()

    try:
        init_db()
        with SessionLocal() as db:
            report = build_kb_runtime_health(db, ROOT, database_url=DATABASE_URL, config_paths=args.config)
    except OperationalError as exc:
        report = {
            "status": "unreachable",
            "database": {"backend": DATABASE_URL.split(":", 1)[0], "reachable": False},
            "error": str(exc.orig),
            "recommendation": "Start Docker Desktop and run: docker compose up -d postgres",
        }
        _print(report, args.json)
        return 2

    _print(report, args.json)
    if args.require_postgres and not report["database"]["persistent_postgres"]:
        return 3
    return 1 if report["fill"]["totals"]["failed_count"] and not args.allow_failures else 0


def _print(report: dict, as_json: bool) -> None:
    if as_json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return
    print(f"KB Runtime Health: {report['status']}")
    database = report["database"]
    print(f"database={database.get('backend')} reachable={database.get('reachable')} persistent_postgres={database.get('persistent_postgres')}")
    if report["status"] != "healthy":
        print(report.get("recommendation", "Check database runtime."))
        return
    counts = report["counts"]
    print(f"spots={counts['spots']} builds={counts['builds']} solutions={counts['solutions']} done={counts['done_solutions']} real_ev={counts['real_ev_solutions']}")
    print(f"validated={counts['validated_solutions']} warning_quality={counts['warning_solutions']}")
    totals = report["fill"]["totals"]
    print(f"fill_done={totals['done_count']}/{totals['planned_count']} queued={totals['queued_count']} failed={totals['failed_count']}")
    for warning in report["warnings"]:
        print(f"warning: {warning}")


if __name__ == "__main__":
    raise SystemExit(main())
