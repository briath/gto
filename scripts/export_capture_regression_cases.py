from __future__ import annotations

import argparse
import json
import sys
from urllib import request


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Export capture regression cases to JSON fixtures.")
    parser.add_argument("--api-base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--case-type")
    parser.add_argument("--quality-label")
    parser.add_argument("--tag")
    parser.add_argument("--limit", type=int, default=50)
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--target-dir", default="apps/api/tests/fixtures/capture_regression")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    payload = {
        "case_type": args.case_type,
        "quality_label": args.quality_label,
        "tag": args.tag,
        "limit": args.limit,
        "overwrite": args.overwrite,
        "target_dir": args.target_dir,
    }
    data = json.dumps(payload).encode("utf-8")
    endpoint = args.api_base_url.rstrip("/") + "/capture/regression-cases/export"
    req = request.Request(endpoint, data=data, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with request.urlopen(req, timeout=30) as response:
            body = response.read().decode("utf-8")
    except Exception as exc:
        print(f"Export failed: {exc}", file=sys.stderr)
        return 1
    print(body)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
