from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.core.remote_solver_bundle import solve_remote_bundle
from app.solvers.registry import get_solver_adapter, get_solver_runtime_status


def main() -> int:
    parser = argparse.ArgumentParser(description="Solve an exported PokerBOT bundle without database access.")
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--allow-fake", action="store_true")
    parser.add_argument("--workers", type=int, default=int(os.getenv("REMOTE_SOLVER_WORKERS", "1")))
    args = parser.parse_args()

    runtime = get_solver_runtime_status()
    if not runtime["will_use_real_solver"] and not args.allow_fake:
        print(json.dumps({"status": "error", "error": "Real TexasSolver runtime is not configured.", "runtime": runtime}, indent=2))
        return 1
    def report_progress(completed_count, total_count, result):
        print(
            f"[{completed_count}/{total_count}] {result['status']} "
            f"item={result['item_id']} duration={result['duration_seconds']}s",
            flush=True,
        )

    payload = solve_remote_bundle(
        Path(args.input),
        Path(args.output),
        adapter=get_solver_adapter(),
        workers=args.workers,
        progress_callback=report_progress,
    )
    print(
        json.dumps(
            {
                key: payload[key]
                for key in ("bundle_id", "workers", "solve_duration_seconds", "result_count", "done_count", "failed_count")
            },
            indent=2,
        )
    )
    return 1 if payload["failed_count"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
