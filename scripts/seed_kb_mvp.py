from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.core.kb_seed_pack import default_seed_config_path, load_seed_config, run_seed_pack
from app.db.session import SessionLocal, init_db


def main() -> int:
    parser = argparse.ArgumentParser(description="Seed the MVP knowledge base with reproducible BTN vs BB flop spots.")
    parser.add_argument("--config", default=default_seed_config_path())
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--mode", choices=["preview", "inventory", "save", "solve", "build", "run-build", "all"], default="preview")
    parser.add_argument("--run-items", "--max-items", dest="run_items", type=int, default=0)
    parser.add_argument("--config-id", default=None)
    parser.add_argument("--solver-kind", default=None)
    parser.add_argument("--solver-version", default=None)
    parser.add_argument("--strict-real", action="store_true")
    parser.add_argument("--retry-failed", action="store_true")
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--force-new-build", action="store_true")
    parser.add_argument("--summary-only", action="store_true")
    args = parser.parse_args()

    config = load_seed_config(args.config)
    init_db()
    try:
        with SessionLocal() as db:
            result = run_seed_pack(
                db,
                config,
                mode=args.mode,
                limit=args.limit or None,
                overwrite=args.overwrite,
                run_items=args.run_items,
                force_new_build=args.force_new_build,
                config_id=args.config_id,
                solver_kind=args.solver_kind,
                solver_version=args.solver_version,
                strict_real=args.strict_real,
                retry_failed=args.retry_failed,
            )
    except ValueError as exc:
        print(json.dumps({"status": "error", "error": str(exc)}, indent=2, ensure_ascii=False))
        return 1
    payload = result.to_dict()
    if args.summary_only:
        payload["spot_ids"] = []
        payload["solution_ids"] = []
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 1 if result.failed_count else 0


if __name__ == "__main__":
    raise SystemExit(main())
