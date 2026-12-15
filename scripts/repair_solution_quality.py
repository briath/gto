from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.core.kb_seed_pack import build_seed_inventory, generate_seed_situations, load_seed_config
from app.core.mass_fill_control import assert_mass_fill_database_url
from app.core.solution_quality_repair import list_solution_quality_issues_for_pack, repair_solution_quality_for_pack
from app.db.session import DATABASE_URL, SessionLocal, init_db


def main() -> int:
    parser = argparse.ArgumentParser(description="Re-evaluate and optionally repair saved solution quality metadata.")
    parser.add_argument("--config", required=True, help="Seed config path.")
    parser.add_argument("--apply", action="store_true", help="Write repaired metadata back to solution_records.")
    parser.add_argument("--issues", action="store_true", help="Only list non-validated/non-EV-backed done solutions.")
    parser.add_argument("--limit", type=int, default=None, help="Maximum pack items to inspect per build.")
    parser.add_argument("--strict-db", action="store_true", help="Fail unless DATABASE_URL points at Postgres.")
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON.")
    args = parser.parse_args()

    if args.strict_db:
        try:
            assert_mass_fill_database_url(DATABASE_URL)
        except ValueError as exc:
            print(str(exc), file=sys.stderr)
            return 2

    config = load_seed_config(args.config)
    generated = generate_seed_situations(config)
    init_db()
    with SessionLocal() as db:
        inventory = build_seed_inventory(db, config, generated_count=len(generated))
        builds = inventory.metadata.get("builds", []) if inventory.metadata else []
        results = []
        for build in builds:
            pack_id = build.get("pack_id")
            config_id = build.get("config_id")
            if not pack_id or not config_id:
                continue
            if args.issues:
                results.append(list_solution_quality_issues_for_pack(db, str(pack_id), str(config_id), limit=args.limit))
            else:
                results.append(
                    repair_solution_quality_for_pack(
                        db,
                        str(pack_id),
                        str(config_id),
                        apply=args.apply,
                        limit=args.limit,
                    )
                )

    summary = {
        "config": args.config,
        "scope_id": config["scope_id"],
        "apply": args.apply,
        "build_count": len(results),
        "checked_count": sum(item["checked_count"] for item in results),
        "repairable_count": sum(item.get("repairable_count", 0) for item in results),
        "repaired_count": sum(item.get("repaired_count", 0) for item in results),
        "issue_count": sum(item.get("issue_count", 0) for item in results),
        "error_count": sum(item.get("error_count", 0) for item in results),
        "results": results,
    }
    if args.json:
        print(json.dumps(summary, indent=2, ensure_ascii=False))
    else:
        mode = "issues" if args.issues else "repair"
        print(f"Quality {mode} scope={summary['scope_id']} apply={summary['apply']}")
        print(f"checked={summary['checked_count']} repairable={summary['repairable_count']} repaired={summary['repaired_count']} issues={summary['issue_count']} errors={summary['error_count']}")
        for result in results:
            print(f"{result['pack_id']}: checked={result['checked_count']} repairable={result.get('repairable_count', 0)} repaired={result.get('repaired_count', 0)} issues={result.get('issue_count', 0)}")
            for issue in result.get("issues", [])[:20]:
                print(f"  issue: {issue['solution_id']} {'; '.join(issue['reasons'])}")
                for check in issue.get("quality_checks", []):
                    if check.get("status") != "ok":
                        print(f"    {check.get('name')}: {check.get('status')} - {check.get('message')}")
            for error in result.get("errors", []):
                print(f"  error: {error}")
    return 1 if summary["error_count"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
