from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.db.session import SessionLocal, init_db
from app.core.decision_response_compact import compact_decision_json_response
from app.main import advise_decision_from_json
from app.models.schemas import DecisionJsonRequest


def main() -> int:
    parser = argparse.ArgumentParser(description="Answer a poker decision from a JSON table situation.")
    parser.add_argument("path", help="Path to decision JSON file.")
    parser.add_argument("--compact", action="store_true", help="Print compact user-facing answer JSON.")
    args = parser.parse_args()

    with open(args.path, "r", encoding="utf-8") as handle:
        payload = json.load(handle)

    init_db()
    with SessionLocal() as db:
        response = advise_decision_from_json(DecisionJsonRequest.model_validate(payload), db)
    if args.compact:
        print(json.dumps(compact_decision_json_response(response), indent=2, ensure_ascii=False))
    else:
        print(response.model_dump_json(indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
