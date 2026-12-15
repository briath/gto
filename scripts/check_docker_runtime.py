from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.core.docker_runtime import wait_for_docker_runtime


def main() -> int:
    parser = argparse.ArgumentParser(description="Wait until Docker engine is ready.")
    parser.add_argument("--wait-seconds", type=int, default=30)
    parser.add_argument("--interval-seconds", type=float, default=2.0)
    args = parser.parse_args()

    report = wait_for_docker_runtime(wait_seconds=args.wait_seconds, interval_seconds=args.interval_seconds)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["ready"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
