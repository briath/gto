from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.core.approx_mlp_model import train_approx_mlp_model


def main() -> int:
    parser = argparse.ArgumentParser(description="Train an offline sklearn MLP experiment from PokerBOT exact solutions.")
    parser.add_argument("--input", default="datasets/solver_training/splits/train.jsonl")
    parser.add_argument("--output", default="models/approx_mlp/btn_vs_bb_flop_v1.joblib")
    parser.add_argument("--max-iter", type=int, default=400)
    args = parser.parse_args()
    print(json.dumps(train_approx_mlp_model(ROOT / args.input, ROOT / args.output, max_iter=args.max_iter), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
