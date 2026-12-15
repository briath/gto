from __future__ import annotations

import argparse
import os
import socket
import time
from dataclasses import dataclass
from typing import Optional

from app.core.batch_runner import run_batch_solve
from app.db.repositories import get_batch_solve_job, list_batch_solve_jobs
from app.db.session import SessionLocal, init_db
from app.models.schemas import BatchSolveRunRequest


@dataclass
class WorkerResult:
    processed_batches: int = 0
    processed_items: int = 0


def build_worker_id(prefix: str = "batch-worker") -> str:
    return f"{prefix}:{socket.gethostname()}:{os.getpid()}"


def run_worker_once(
    batch_id: Optional[int] = None,
    max_items: int = 100,
    retry_failed: bool = False,
    stop_on_error: bool = False,
    worker_id: Optional[str] = None,
) -> WorkerResult:
    init_db()
    worker_id = worker_id or build_worker_id()
    result = WorkerResult()
    with SessionLocal() as db:
        batches = [get_batch_solve_job(db, batch_id)] if batch_id is not None else list_batch_solve_jobs(db)
        for batch in [item for item in batches if item is not None]:
            if batch.status not in {"queued", "running"}:
                continue
            before_done = batch.done_count + batch.failed_count + batch.skipped_count + batch.cancelled_count
            updated = run_batch_solve(
                db,
                batch.id,
                BatchSolveRunRequest(
                    max_items=max_items,
                    retry_failed=retry_failed,
                    stop_on_error=stop_on_error,
                ),
                worker_id=worker_id,
            )
            after_done = updated.done_count + updated.failed_count + updated.skipped_count + updated.cancelled_count
            result.processed_batches += 1
            result.processed_items += max(after_done - before_done, 0)
            if result.processed_items >= max_items:
                break
    return result


def run_worker_loop(
    batch_id: Optional[int] = None,
    max_items: int = 100,
    retry_failed: bool = False,
    stop_on_error: bool = False,
    poll_interval: float = 5.0,
    worker_id: Optional[str] = None,
) -> None:
    worker_id = worker_id or build_worker_id()
    while True:
        result = run_worker_once(
            batch_id=batch_id,
            max_items=max_items,
            retry_failed=retry_failed,
            stop_on_error=stop_on_error,
            worker_id=worker_id,
        )
        if result.processed_items == 0:
            time.sleep(poll_interval)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run PokerBOT batch solver worker.")
    parser.add_argument("--batch-id", type=int, default=None)
    parser.add_argument("--max-items", type=int, default=100)
    parser.add_argument("--poll-interval", type=float, default=5.0)
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--retry-failed", action="store_true")
    parser.add_argument("--stop-on-error", action="store_true")
    parser.add_argument("--worker-id", default=None)
    args = parser.parse_args()

    if args.once:
        result = run_worker_once(
            batch_id=args.batch_id,
            max_items=args.max_items,
            retry_failed=args.retry_failed,
            stop_on_error=args.stop_on_error,
            worker_id=args.worker_id,
        )
        print(f"processed_batches={result.processed_batches} processed_items={result.processed_items}")
        return 0

    run_worker_loop(
        batch_id=args.batch_id,
        max_items=args.max_items,
        retry_failed=args.retry_failed,
        stop_on_error=args.stop_on_error,
        poll_interval=args.poll_interval,
        worker_id=args.worker_id,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
