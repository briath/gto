from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional


DEFAULT_OUT_DIR = Path("apps/api/tests/fixtures/advice_smoke")
CASE_ID_RE = re.compile(r"^[a-zA-Z0-9_-]+$")


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Export a /decision/advice smoke fixture.")
    parser.add_argument("--case-id", required=True)
    parser.add_argument("--description", required=True)
    parser.add_argument("--request-json", required=True, help="Path to JSON request payload for /decision/advice.")
    parser.add_argument("--expected-status", required=True)
    parser.add_argument("--expected-source", required=True)
    parser.add_argument("--requires-best-action", choices=["true", "false"], required=True)
    parser.add_argument("--allowed-warning", action="append", default=[])
    parser.add_argument("--api-smoke", action="store_true")
    parser.add_argument("--setup-dependent", action="store_true")
    parser.add_argument("--out-dir", default=str(DEFAULT_OUT_DIR))
    parser.add_argument("--force", action="store_true")
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    try:
        path = export_fixture(args)
    except Exception as exc:
        print(f"Advice fixture export error: {exc}", file=sys.stderr)
        return 2
    print(f"Exported advice fixture: {path}")
    return 0


def export_fixture(args: argparse.Namespace) -> Path:
    if not CASE_ID_RE.match(args.case_id):
        raise ValueError("case-id may contain only letters, numbers, underscore, and dash.")
    request_path = Path(args.request_json)
    if not request_path.exists():
        raise FileNotFoundError(f"Request JSON not found: {request_path}")
    request_payload = json.loads(request_path.read_text(encoding="utf-8"))
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{args.case_id}.json"
    if out_path.exists() and not args.force:
        raise FileExistsError(f"Fixture already exists: {out_path}. Use --force to overwrite.")
    fixture = {
        "case_id": args.case_id,
        "description": args.description,
        "created_at": datetime.utcnow().isoformat(),
        "request": request_payload,
        "expected": {
            "status": args.expected_status,
            "source": args.expected_source,
            "requires_best_action": args.requires_best_action == "true",
            "required_fields": ["summary_ru", "explanation_ru", "warnings", "next_steps", "advisor_response"],
            "allowed_warning_substrings": args.allowed_warning,
            "forbid_exact_gto_mask": args.expected_source != "library",
        },
        "api_smoke": False if args.setup_dependent else bool(args.api_smoke),
    }
    if args.setup_dependent:
        fixture["notes"] = "Setup-dependent; covered by pytest runner."
    out_path.write_text(json.dumps(fixture, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return out_path


if __name__ == "__main__":
    raise SystemExit(main())
