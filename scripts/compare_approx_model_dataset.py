from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.core.approx_exact_compare import compare_model_to_dataset
from app.core.approx_mlp_model import load_approx_mlp_model


def main() -> int:
    parser = argparse.ArgumentParser(description="Build an exact-vs-approximate MLP report for an offline JSONL dataset.")
    parser.add_argument("--dataset", default="datasets/solver_training/splits/test.jsonl")
    parser.add_argument("--model", default="models/approx_mlp/btn_vs_bb_flop_v1.joblib")
    parser.add_argument("--output", default="reports/approx_mlp_exact_comparison.json")
    args = parser.parse_args()
    report = compare_model_to_dataset(load_approx_mlp_model(ROOT / args.model), ROOT / args.dataset)
    output = ROOT / args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
