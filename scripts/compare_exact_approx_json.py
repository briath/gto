from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.core.approx_exact_compare import compare_payload_to_db_exact
from app.core.approx_mlp_model import load_approx_mlp_model
from app.core.decision_json_adapter import parse_decision_json
from app.db.session import SessionLocal, init_db


def main() -> int:
    parser = argparse.ArgumentParser(description="Compare one offline JSON spot: exact stored TexasSolver result vs approximate MLP.")
    parser.add_argument("input")
    parser.add_argument("--model", default="models/approx_mlp/btn_vs_bb_flop_v1.joblib")
    args = parser.parse_args()
    payload = json.loads(Path(args.input).read_text(encoding="utf-8"))
    parsed = parse_decision_json(payload)
    if not parsed.valid or parsed.situation is None:
        print(json.dumps({"status": "invalid_input", "missing_fields": parsed.missing_fields, "errors": parsed.errors}, indent=2))
        return 1
    init_db()
    with SessionLocal() as db:
        report = compare_payload_to_db_exact(db, load_approx_mlp_model(ROOT / args.model), parsed.situation)
    print(json.dumps(report, indent=2))
    return 0 if report["status"] == "compared" else 1


if __name__ == "__main__":
    raise SystemExit(main())
