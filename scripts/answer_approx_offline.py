from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.core.approx_mlp_model import load_approx_mlp_model, predict_approx_mlp_model
from app.core.approx_model_scope import check_approx_btn_vs_bb_flop_scope
from app.core.decision_json_adapter import parse_decision_json


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the guarded offline-only PokerBOT MLP experiment on one JSON spot.")
    parser.add_argument("input")
    parser.add_argument("--model", default="models/approx_mlp/btn_vs_bb_flop_v1.joblib")
    args = parser.parse_args()
    payload = json.loads(Path(args.input).read_text(encoding="utf-8"))
    parsed = parse_decision_json(payload)
    if not parsed.valid or parsed.situation is None:
        print(json.dumps({"status": "invalid_input", "missing_fields": parsed.missing_fields, "errors": parsed.errors}, indent=2))
        return 1
    scope = check_approx_btn_vs_bb_flop_scope(parsed.situation)
    if not scope["eligible"]:
        print(json.dumps({"status": "unsupported_scope", **scope}, indent=2))
        return 1
    prediction = predict_approx_mlp_model(load_approx_mlp_model(ROOT / args.model), parsed.situation.model_dump(mode="json"))
    print(
        json.dumps(
            {
                "status": "approximate_offline_experiment",
                "scope": scope["scope"],
                "warning": "Approximate model output is not an exact GTO solution. Use for offline study experiments only.",
                "prediction": prediction,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
