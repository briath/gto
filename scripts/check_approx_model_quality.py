from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.core.approx_model_quality_gate import check_approx_model_quality


def main() -> int:
    parser = argparse.ArgumentParser(description="Block approximate PokerBOT models that are not ready for API experiments.")
    parser.add_argument("--input", default="reports/approx_knn_test_evaluation.json")
    parser.add_argument("--output", default="reports/approx_knn_quality_gate.json")
    parser.add_argument("--min-accuracy", type=float, default=0.85)
    parser.add_argument("--max-ev-error-bb", type=float, default=0.35)
    args = parser.parse_args()
    report = check_approx_model_quality(
        ROOT / args.input,
        min_best_action_accuracy=args.min_accuracy,
        max_mean_best_ev_abs_error_bb=args.max_ev_error_bb,
    )
    output = ROOT / args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["eligible_for_api_fallback"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
