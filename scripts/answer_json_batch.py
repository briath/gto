from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.core.decision_response_compact import compact_decision_json_response
from app.db.session import SessionLocal, init_db
from app.main import advise_decision_from_json
from app.models.schemas import DecisionJsonRequest


def main() -> int:
    parser = argparse.ArgumentParser(description="Answer multiple poker decision JSON files.")
    parser.add_argument("paths", nargs="+", help="JSON files or directories with *.json files.")
    parser.add_argument("--fail-on-missing", action="store_true", help="Exit non-zero when any answer is not ready/library.")
    parser.add_argument("--exact-only", action="store_true", help="Disable similar and fallback answers for coverage checks.")
    parser.add_argument("--output", help="Optional UTF-8 JSON report path.")
    args = parser.parse_args()

    files = _resolve_files(args.paths)
    init_db()
    results = []
    with SessionLocal() as db:
        for path in files:
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
                if args.exact_only:
                    payload["allow_similar"] = False
                    payload["allow_mock_fallback"] = False
                    payload["auto_queue"] = False
                response = advise_decision_from_json(DecisionJsonRequest.model_validate(payload), db)
                answer = compact_decision_json_response(response)
                answer["file"] = str(path)
                results.append(answer)
            except Exception as exc:
                results.append({"file": str(path), "status": "error", "source": "error", "error": str(exc)})

    summary = {
        "total": len(results),
        "ready": len([item for item in results if item.get("status") == "ready" and item.get("source") == "library"]),
        "queued": len([item for item in results if item.get("status") == "queued"]),
        "fallback": len([item for item in results if item.get("source") == "mock_fallback"]),
        "error": len([item for item in results if item.get("status") == "error"]),
    }
    output = {"summary": summary, "results": results}
    if args.output:
        report_path = Path(args.output)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(output, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(output, indent=2, ensure_ascii=False))
    if args.fail_on_missing and summary["ready"] != summary["total"]:
        return 1
    return 1 if summary["error"] else 0


def _resolve_files(paths: list[str]) -> list[Path]:
    files: list[Path] = []
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            files.extend(sorted(path.glob("*.json")))
        else:
            files.append(path)
    return files


if __name__ == "__main__":
    raise SystemExit(main())
