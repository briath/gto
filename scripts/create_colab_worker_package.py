from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.core.colab_worker_package import create_colab_worker_package


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a secret-free PokerBOT source archive for the Colab solver notebook.")
    parser.add_argument("--output", default="remote_io/pokerbot_colab_worker.zip")
    args = parser.parse_args()

    output_path = ROOT / args.output
    files = create_colab_worker_package(ROOT, output_path)
    print(json.dumps({"output": str(output_path), "file_count": len(files)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
