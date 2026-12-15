from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.core.colab_result_ingest import ingest_colab_result
from app.db.session import SessionLocal, init_db


def main() -> int:
    parser = argparse.ArgumentParser(description="Import and archive a downloaded Colab TexasSolver result.")
    parser.add_argument("--input", default="remote_io/pokerbot_remote_result.json")
    parser.add_argument("--archive-dir", default="remote_io/archive")
    args = parser.parse_args()

    init_db()
    with SessionLocal() as db:
        payload = ingest_colab_result(db, ROOT / args.input, ROOT / args.archive_dir)
    print(json.dumps(payload, indent=2))
    return 1 if payload["failed_count"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
