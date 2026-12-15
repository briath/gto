from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.core.colab_drive_queue import stage_colab_drive_plan


def main() -> int:
    parser = argparse.ArgumentParser(description="Stage a reserved parallel Colab plan into a Google Drive synced directory.")
    parser.add_argument("--plan", required=True)
    parser.add_argument("--drive-dir", default="remote_io/drive_queue_staging")
    parser.add_argument("--source-dir", default="remote_io")
    args = parser.parse_args()

    payload = stage_colab_drive_plan(
        plan_path=ROOT / args.plan,
        source_dir=ROOT / args.source_dir,
        drive_dir=ROOT / args.drive_dir,
    )
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
