from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.core.kb_sample_export import export_ready_decision_json_samples
from app.core.kb_seed_pack import build_seed_inventory, generate_seed_situations, load_seed_config
from app.core.mass_fill_control import assert_mass_fill_database_url
from app.db.session import DATABASE_URL, SessionLocal, init_db


def main() -> int:
    parser = argparse.ArgumentParser(description="Export ready real-solver KB rows as decision JSON examples.")
    parser.add_argument("--config", required=True, help="Seed config path.")
    parser.add_argument("--target-dir", default="examples/decision_json/ready_kb", help="Export directory.")
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--strict-db", action="store_true")
    args = parser.parse_args()

    if args.strict_db:
        assert_mass_fill_database_url(DATABASE_URL)
    config = load_seed_config(args.config)
    generated = generate_seed_situations(config)
    init_db()
    with SessionLocal() as db:
        inventory = build_seed_inventory(db, config, generated_count=len(generated))
        builds = inventory.metadata.get("builds", []) if inventory.metadata else []
        if not builds:
            print(json.dumps({"status": "no_build", "scope_id": config["scope_id"]}, indent=2, ensure_ascii=False))
            return 1
        build = builds[0]
        report = export_ready_decision_json_samples(
            db,
            pack_id=str(build["pack_id"]),
            config_id=str(build["config_id"]),
            target_dir=ROOT / args.target_dir,
            limit=args.limit,
            overwrite=args.overwrite,
        )
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
