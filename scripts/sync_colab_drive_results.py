from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.core.colab_drive_queue import sync_colab_drive_results


def main() -> int:
    parser = argparse.ArgumentParser(description="Copy Colab Drive result files into the local revision-guarded result inbox.")
    parser.add_argument("--drive-dir", required=True)
    parser.add_argument("--inbox-dir", default="remote_io")
    args = parser.parse_args()

    payload = sync_colab_drive_results(drive_dir=ROOT / args.drive_dir, inbox_dir=ROOT / args.inbox_dir)
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 1 if payload["conflict_file_count"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
