from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.core.approx_model_manifest import build_approx_model_manifest, write_approx_model_manifest


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a reproducible manifest for an offline approximate PokerBOT model.")
    parser.add_argument("--model", default="models/approx_mlp/btn_vs_bb_flop_shadow_reserved_v2.joblib")
    parser.add_argument("--dataset", default="datasets/solver_training/texas_solver_validated.jsonl")
    parser.add_argument("--split-dir", default="datasets/solver_training/shadow_splits")
    parser.add_argument("--report", action="append", default=[])
    parser.add_argument("--output", default="models/approx_mlp/btn_vs_bb_flop_shadow_reserved_v2.manifest.json")
    args = parser.parse_args()
    manifest = build_approx_model_manifest(
        model_path=ROOT / args.model,
        dataset_path=ROOT / args.dataset,
        split_dir=ROOT / args.split_dir,
        report_paths=[ROOT / path for path in args.report],
    )
    write_approx_model_manifest(ROOT / args.output, manifest)
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
