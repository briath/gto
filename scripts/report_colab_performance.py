from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.core.colab_performance import build_colab_performance_report


def main() -> int:
    parser = argparse.ArgumentParser(description="Report archived Colab solve performance and recommend a conservative lane size.")
    parser.add_argument("--archive-dir", default="remote_io/archive")
    parser.add_argument("--hours", type=float, default=2.0)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--utilization", type=float, default=0.85)
    parser.add_argument("--fallback-seconds-per-item", type=float, default=150.0)
    args = parser.parse_args()
    payload = build_colab_performance_report(
        ROOT / args.archive_dir,
        hours=args.hours,
        workers=args.workers,
        utilization=args.utilization,
        fallback_seconds_per_item=args.fallback_seconds_per_item,
    )
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
