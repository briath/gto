from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.core.training_dataset_export import export_solver_training_dataset
from app.core.training_snapshot_status import clear_training_snapshot_invalidation
from app.db.session import SessionLocal, init_db


def main() -> int:
    parser = argparse.ArgumentParser(description="Export validated real TexasSolver rows as a versioned JSONL training dataset.")
    parser.add_argument("--output", default="datasets/solver_training/texas_solver_validated.jsonl")
    parser.add_argument("--include-warning", action="store_true")
    parser.add_argument("--manifest", default="datasets/solver_training/texas_solver_validated.manifest.json")
    args = parser.parse_args()

    init_db()
    with SessionLocal() as db:
        manifest = export_solver_training_dataset(db, ROOT / args.output, include_warning=args.include_warning)
    manifest_path = ROOT / args.manifest
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    manifest["cleared_invalidation"] = clear_training_snapshot_invalidation(manifest_path)
    print(json.dumps(manifest, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
