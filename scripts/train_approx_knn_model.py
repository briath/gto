from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.core.approx_knn_model import train_approx_knn_model


def main() -> int:
    parser = argparse.ArgumentParser(description="Train the transparent PokerBOT approximate nearest-neighbor baseline.")
    parser.add_argument("--input", default="datasets/solver_training/splits/train.jsonl")
    parser.add_argument("--output", default="models/approx_knn/btn_vs_bb_flop_v1.json")
    parser.add_argument("--neighbors", type=int, default=3)
    args = parser.parse_args()
    report = train_approx_knn_model(ROOT / args.input, ROOT / args.output, neighbors=args.neighbors)
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
