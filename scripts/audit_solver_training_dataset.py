from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.core.training_dataset_audit import audit_solver_training_dataset


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit and split a PokerBOT TexasSolver JSONL dataset.")
    parser.add_argument("--input", default="datasets/solver_training/texas_solver_validated.jsonl")
    parser.add_argument("--split-dir", default="datasets/solver_training/splits")
    parser.add_argument("--manifest", default="datasets/solver_training/audit.manifest.json")
    parser.add_argument("--with-shadow", action="store_true")
    args = parser.parse_args()

    report = audit_solver_training_dataset(ROOT / args.input, ROOT / args.split_dir, include_shadow=args.with_shadow)
    manifest_path = ROOT / args.manifest
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["status"] == "valid" else 1


if __name__ == "__main__":
    raise SystemExit(main())
