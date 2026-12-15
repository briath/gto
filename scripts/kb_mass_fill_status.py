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
from app.db.session import DATABASE_URL, SessionLocal, init_db


def main() -> int:
    parser = argparse.ArgumentParser(description="Show mass knowledge-base fill status across seed configs.")
    parser.add_argument("--config", action="append", default=None, help="Seed config path. Can be passed multiple times.")
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON.")
    parser.add_argument("--strict-db", action="store_true", help="Fail unless DATABASE_URL points at Postgres.")
    parser.add_argument("--strict-quality", action="store_true", help="Fail when any config has quality warnings.")
    parser.add_argument("--allow-failures", action="store_true", help="Report failed items without returning a non-zero exit code.")
    args = parser.parse_args()

    if args.strict_db:
        try:
            assert_mass_fill_database_url(DATABASE_URL)
        except ValueError as exc:
            print(str(exc), file=sys.stderr)
            return 2

    init_db()
    with SessionLocal() as db:
        report = build_mass_fill_report(db, ROOT, args.config)

    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        _print_human(report)
    has_quality_warnings = any(item.get("warnings") for item in report["configs"])
    if args.strict_quality and has_quality_warnings:
        return 3
    return 1 if report["totals"]["failed_count"] and not args.allow_failures else 0


def _print_human(report: dict) -> None:
    totals = report["totals"]
    print("Mass Fill Status")
    print(f"configs={totals['configs']} planned={totals['planned_count']} done={totals['done_count']} queued={totals['queued_count']} failed={totals['failed_count']} progress={totals['progress_percent']}%")
    print(f"usable={totals['usable_count']} validated={totals['validated_count']} warning_quality={totals['warning_quality_count']} ev_backed={totals['ev_backed_count']} real={totals['real_count']} demo={totals['demo_count']}")
    plan = report.get("plan", {})
    print(f"next_action={plan.get('next_action')} next_scope={plan.get('next_scope_id')} next_config={plan.get('next_config_path')}")
    for item in report["configs"]:
        print("")
        print(f"{item['scope_id']}: {item['done_count']}/{item['planned_count']} done, queued={item['queued_count']}, failed={item['failed_count']}, progress={item['progress_percent']}%")
        print(f"  build={item['primary_build_id']} solver={item['solver_kind']} generated={item['generated_count']}")
        if item["coverage"]["stack_depth_bb"]:
            print(f"  stacks={item['coverage']['stack_depth_bb']}")
        if item["warnings"]:
            for warning in item["warnings"]:
                print(f"  warning: {warning}")


if __name__ == "__main__":
    raise SystemExit(main())
