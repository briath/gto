from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.core.colab_result_inbox import ingest_colab_result_inbox
from app.db.session import SessionLocal, init_db


def main() -> int:
    parser = argparse.ArgumentParser(description="Import every downloaded revision-guarded Colab result in the inbox.")
    parser.add_argument("--directory", default="remote_io")
    parser.add_argument("--archive-dir", default="remote_io/archive")
    parser.add_argument("--pattern", default="*.result.json")
    args = parser.parse_args()

    init_db()
    with SessionLocal() as db:
        payload = ingest_colab_result_inbox(
            db,
            inbox_dir=ROOT / args.directory,
            archive_dir=ROOT / args.archive_dir,
            pattern=args.pattern,
        )
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 1 if payload["rejected_file_count"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
