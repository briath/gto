from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
API_ROOT = ROOT / "apps" / "api"
if str(API_ROOT) not in sys.path:
    sys.path.insert(0, str(API_ROOT))

from app.core.mvp_run_jobs import recover_stuck_mvp_run_jobs, run_mvp_worker_loop, run_queued_mvp_run_jobs  # noqa: E402
from app.db.session import SessionLocal, init_db  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run queued MVP run jobs once.")
    parser.add_argument("--max-jobs", type=int, default=1, help="Maximum queued run jobs to execute, 1..20.")
    parser.add_argument("--loop", action="store_true", help="Keep polling for queued MVP run jobs.")
    parser.add_argument("--sleep-seconds", type=float, default=5.0, help="Sleep between loop iterations when --loop is enabled.")
    parser.add_argument("--max-loops", type=int, default=None, help="Optional loop limit for supervised/test runs.")
    parser.add_argument("--worker-id", default="mvp-worker-local", help="Stable worker id for heartbeat/status.")
    parser.add_argument("--heartbeat", action="store_true", help="Write worker heartbeat/status rows.")
    parser.add_argument("--stop-on-error", action="store_true", help="Stop after the first failed run job.")
    parser.add_argument("--recover-stuck", action="store_true", help="Recover stuck queued/running MVP run jobs before worker execution.")
    parser.add_argument("--recover-dry-run", action="store_true", help="Preview stuck MVP run job recovery without changing rows.")
    parser.add_argument("--max-age-seconds", type=int, default=300, help="Minimum stale running heartbeat age for recovery.")
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON summary.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    max_jobs = max(1, min(args.max_jobs, 20))
    init_db()
    recovery_payload = None
    if args.recover_stuck:
        with SessionLocal() as db:
            recovery = recover_stuck_mvp_run_jobs(
                db,
                max_age_seconds=args.max_age_seconds,
                dry_run=args.recover_dry_run,
                limit=max_jobs,
            )
            recovery_payload = recovery.model_dump(mode="json")
        if not args.loop:
            if args.json:
                print(json.dumps({"recovery": recovery_payload}, sort_keys=True))
            else:
                print(
                    "MVP run recovery: "
                    f"selected={recovery_payload['selected_count']} recovered={recovery_payload['recovered_count']} "
                    f"dry_run={recovery_payload['dry_run']}"
                )
                print(recovery_payload["next_step"])
            return 0
    if args.loop:
        summary = run_mvp_worker_loop(
            SessionLocal,
            worker_id=args.worker_id,
            max_jobs=max_jobs,
            sleep_seconds=args.sleep_seconds,
            max_loops=args.max_loops,
            stop_on_error=args.stop_on_error,
            heartbeat=True,
        )
    else:
        with SessionLocal() as db:
            summary = run_queued_mvp_run_jobs(db, max_jobs=max_jobs, stop_on_error=args.stop_on_error)

    payload = summary.to_dict()
    if recovery_payload is not None:
        payload["startup_recovery"] = recovery_payload
    if args.json:
        print(json.dumps(payload, sort_keys=True))
    elif summary.picked_count == 0:
        print("No queued MVP run jobs.")
    else:
        print(
            "MVP run worker: "
            f"picked={summary.picked_count} done={summary.done_count} failed={summary.failed_count} "
            f"cancelled={summary.cancelled_count} skipped={summary.skipped_count} recovered={summary.recovered_count} "
            f"heartbeats={summary.heartbeat_renewal_count} processed={summary.total_processed_count} runs={summary.run_ids}"
        )
        for error in summary.errors:
            print(f"ERROR: {error}")
    return 1 if summary.failed_count and args.stop_on_error else 0


if __name__ == "__main__":
    raise SystemExit(main())
