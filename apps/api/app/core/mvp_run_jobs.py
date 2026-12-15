from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.batch_runner import run_batch_solve
from app.core.mvp_coverage import build_mvp_coverage
from app.core.mvp_scope import MVP_SCOPE_ID, evaluate_mvp_situation
from app.db.repositories import (
    claim_next_mvp_run_job,
    clear_mvp_run_claim,
    create_mvp_run_event,
    get_batch_solve_job,
    get_mvp_run_job,
    get_spot_definition,
    get_mvp_worker_status,
    list_batch_solve_items,
    list_solution_records,
    list_solver_config_versions,
    list_spot_definitions,
    list_spot_pack_items,
    list_spot_packs,
    list_stuck_mvp_run_jobs,
    mark_mvp_run_done,
    mark_mvp_run_cancelled,
    mark_mvp_run_failed,
    mark_mvp_run_running,
    mark_mvp_worker_failed,
    mark_mvp_worker_heartbeat,
    mark_mvp_worker_stopped,
    renew_mvp_run_claim,
    renew_mvp_run_claim_for_worker,
    recover_mvp_run_to_queue,
    is_mvp_run_cancel_requested,
    save_mvp_run_progress,
    upsert_mvp_worker_status,
)
from app.models.schemas import (
    BatchSolveRead,
    BatchSolveRunRequest,
    MvpRunChunkIteration,
    MvpRunProgressChunk,
    MvpRunProgressSnapshot,
    MvpRunRecoveryItem,
    MvpRunRecoveryResponse,
    MvpRunUntilLimitRequest,
    MvpRunUntilLimitResponse,
    PokerSituation,
    SpotPackRead,
)


@dataclass
class MvpRunWorkerSummary:
    picked_count: int = 0
    done_count: int = 0
    failed_count: int = 0
    skipped_count: int = 0
    recovered_count: int = 0
    cancelled_count: int = 0
    heartbeat_renewal_count: int = 0
    total_processed_count: int = 0
    run_ids: List[int] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    progress_snapshots: Dict[int, Dict[str, Any]] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "picked_count": self.picked_count,
            "done_count": self.done_count,
            "failed_count": self.failed_count,
            "skipped_count": self.skipped_count,
            "recovered_count": self.recovered_count,
            "cancelled_count": self.cancelled_count,
            "heartbeat_renewal_count": self.heartbeat_renewal_count,
            "total_processed_count": self.total_processed_count,
            "run_ids": self.run_ids,
            "errors": self.errors,
            "progress_snapshots": self.progress_snapshots,
        }


@dataclass
class MvpRunHeartbeatStats:
    renewal_count: int = 0
    warnings: List[str] = field(default_factory=list)
    last_renewed_at: Optional[datetime] = None


def execute_mvp_run_job(
    db: Session,
    run,
    worker_id: Optional[str] = None,
    lease_seconds: int = 120,
    heartbeat_interval_seconds: int = 30,
    heartbeat_stats: Optional[MvpRunHeartbeatStats] = None,
) -> Any:
    if run.status != "queued":
        return run
    if run.claimed_by and worker_id and run.claimed_by != worker_id:
        return run
    run = mark_mvp_run_running(db, run)
    if run.claimed_by:
        run = renew_mvp_run_claim(db, run, lease_seconds=lease_seconds)
        if heartbeat_stats is not None:
            heartbeat_stats.renewal_count += 1
            heartbeat_stats.last_renewed_at = run.heartbeat_at
    batch = get_batch_solve_job(db, run.batch_id)
    if batch is None:
        return clear_mvp_run_claim(db, mark_mvp_run_failed(db, run, "Batch not found"))
    request = MvpRunUntilLimitRequest(
        max_chunks=run.max_chunks,
        max_items_per_chunk=run.max_items_per_chunk,
        retry_failed=run.retry_failed,
        stop_on_error=run.stop_on_error,
        stop_when_queue_empty=run.stop_when_queue_empty,
        dry_run=False,
    )
    heartbeat = _build_mvp_run_heartbeat(
        db,
        run_id=run.id,
        worker_id=worker_id,
        lease_seconds=lease_seconds,
        heartbeat_interval_seconds=heartbeat_interval_seconds,
        stats=heartbeat_stats,
    )
    try:
        heartbeat(force=True, note="before_run")
        on_progress = _build_mvp_run_progress_writer(db, run.id)
        result = run_mvp_batch_until_limit(
            db,
            batch,
            request,
            heartbeat=heartbeat,
            should_stop=_build_mvp_run_cancel_checker(db, run.id),
            on_progress=on_progress,
        )
        heartbeat(force=True, note="before_done")
    except Exception as exc:
        latest = get_mvp_run_job(db, run.id)
        if latest is not None and (not worker_id or latest.claimed_by in {None, worker_id}):
            return clear_mvp_run_claim(db, mark_mvp_run_failed(db, latest, _error_message(exc)))
        raise
    latest = get_mvp_run_job(db, run.id) or run
    if result.stopped_reason == "cancel_requested" or is_mvp_run_cancel_requested(latest):
        return mark_mvp_run_cancelled(
            db,
            latest,
            result_json=result.model_dump_json(),
            processed=result.total_processed_count,
            done_delta=result.total_done_delta,
            failed_delta=result.total_failed_delta,
            stopped_reason="cancel_requested",
        )
    return clear_mvp_run_claim(db, mark_mvp_run_done(
        db,
        latest,
        result.model_dump_json(),
        processed=result.total_processed_count,
        done_delta=result.total_done_delta,
        failed_delta=result.total_failed_delta,
        stopped_reason=result.stopped_reason,
    ))


def run_queued_mvp_run_jobs(db: Session, max_jobs: int = 1, stop_on_error: bool = False, worker_id: str = "mvp-worker") -> MvpRunWorkerSummary:
    safe_max_jobs = max(1, min(int(max_jobs), 20))
    summary = MvpRunWorkerSummary()
    recovery = recover_stuck_mvp_run_jobs(db, dry_run=False, limit=safe_max_jobs, max_age_seconds=300)
    summary.recovered_count += recovery.recovered_count
    for _ in range(safe_max_jobs):
        run = claim_next_mvp_run_job(db, worker_id, lease_seconds=120)
        if run is None:
            break
        summary.picked_count += 1
        heartbeat_stats = MvpRunHeartbeatStats()
        updated = execute_mvp_run_job(db, run, worker_id=worker_id, heartbeat_stats=heartbeat_stats)
        summary.heartbeat_renewal_count += heartbeat_stats.renewal_count
        summary.errors.extend(heartbeat_stats.warnings)
        summary.run_ids.append(updated.id)
        progress = parse_mvp_run_progress(updated)
        if progress is not None:
            summary.progress_snapshots[updated.id] = progress.model_dump(mode="json")
        if updated.status == "done":
            summary.done_count += 1
            summary.total_processed_count += updated.total_processed_count or 0
        elif updated.status == "failed":
            summary.failed_count += 1
            if updated.error:
                summary.errors.append(f"run {updated.id}: {updated.error}")
            if stop_on_error:
                break
        elif updated.status == "cancelled":
            summary.cancelled_count += 1
        else:
            summary.skipped_count += 1
    return summary


def run_mvp_worker_loop(
    db_factory,
    *,
    worker_id: str = "mvp-worker-local",
    max_jobs: int = 1,
    sleep_seconds: float = 5.0,
    max_loops: Optional[int] = None,
    stop_on_error: bool = False,
    heartbeat: bool = True,
) -> MvpRunWorkerSummary:
    safe_max_jobs = max(1, min(int(max_jobs), 20))
    safe_sleep_seconds = max(float(sleep_seconds), 1.0)
    total = MvpRunWorkerSummary()
    loop_index = 0
    worker = None
    try:
        with db_factory() as db:
            worker = upsert_mvp_worker_status(
                db,
                worker_id=worker_id,
                status="running",
                metadata_json=json.dumps({"max_jobs": safe_max_jobs, "loop": bool(max_loops != 1)}, sort_keys=True),
            )
        while True:
            loop_index += 1
            with db_factory() as db:
                if heartbeat:
                    current = get_mvp_worker_status(db, worker_id)
                    if current is not None:
                        mark_mvp_worker_heartbeat(db, current, status="running", metadata_json=json.dumps({"loop_index": loop_index, "max_jobs": safe_max_jobs}, sort_keys=True))
                summary = run_queued_mvp_run_jobs(db, max_jobs=safe_max_jobs, stop_on_error=stop_on_error, worker_id=worker_id)
                total.picked_count += summary.picked_count
                total.done_count += summary.done_count
                total.failed_count += summary.failed_count
                total.skipped_count += summary.skipped_count
                total.recovered_count += summary.recovered_count
                total.cancelled_count += summary.cancelled_count
                total.heartbeat_renewal_count += summary.heartbeat_renewal_count
                total.total_processed_count += summary.total_processed_count
                total.run_ids.extend(summary.run_ids)
                total.errors.extend(summary.errors)
                total.progress_snapshots.update(summary.progress_snapshots)
                current = get_mvp_worker_status(db, worker_id)
                if current is not None:
                    status = "idle" if summary.picked_count == 0 else "running"
                    mark_mvp_worker_heartbeat(
                        db,
                        current,
                        status=status,
                        last_run_job_id=summary.run_ids[-1] if summary.run_ids else None,
                        processed_delta=summary.done_count,
                        failed_delta=summary.failed_count,
                        last_error=summary.errors[-1] if summary.errors else None,
                    )
                if stop_on_error and summary.failed_count:
                    break
            if max_loops is not None and loop_index >= max_loops:
                break
            time.sleep(safe_sleep_seconds)
        with db_factory() as db:
            current = get_mvp_worker_status(db, worker_id)
            if current is not None:
                mark_mvp_worker_stopped(db, current)
    except Exception as exc:
        with db_factory() as db:
            current = get_mvp_worker_status(db, worker_id)
            if current is not None:
                mark_mvp_worker_failed(db, current, _error_message(exc))
        raise
    return total


def recover_stuck_mvp_run_jobs(db: Session, *, max_age_seconds: int = 300, dry_run: bool = True, limit: int = 50) -> MvpRunRecoveryResponse:
    safe_max_age_seconds = max(30, min(int(max_age_seconds), 86400))
    safe_limit = max(1, min(int(limit), 500))
    now = datetime.utcnow()
    runs = list_stuck_mvp_run_jobs(db, max_age_seconds=safe_max_age_seconds, limit=safe_limit, now=now)
    items: List[MvpRunRecoveryItem] = []
    recovered_count = 0
    for run in runs:
        reason, age_seconds = _mvp_run_recovery_reason(run, now, safe_max_age_seconds)
        action = "clear_claim" if run.status == "queued" else "requeue_running"
        items.append(
            MvpRunRecoveryItem(
                run_id=run.id,
                batch_id=run.batch_id,
                status=run.status,
                claimed_by=run.claimed_by,
                claim_expires_at=run.claim_expires_at,
                heartbeat_at=run.heartbeat_at,
                age_seconds=age_seconds,
                reason=reason,
                action="preview_" + action if dry_run else action,
            )
        )
        if dry_run:
            continue
        if run.status == "queued":
            clear_mvp_run_claim(db, run)
            create_mvp_run_event(db, run, event_type="recovered", message="Expired queued MVP run claim cleared.", metadata={"reason": reason})
        else:
            recover_mvp_run_to_queue(db, run, f"Recovered stuck MVP run job: {reason}")
        recovered_count += 1
    next_step = (
        "No stuck MVP run jobs were found."
        if not items
        else "Review the preview, then run recovery with dry_run=false."
        if dry_run
        else f"Recovered {recovered_count} stuck MVP run job(s). Start or continue the MVP worker."
    )
    return MvpRunRecoveryResponse(
        dry_run=dry_run,
        selected_count=len(items),
        recovered_count=recovered_count,
        items=items,
        warnings=[],
        next_step=next_step,
    )


def _build_mvp_run_heartbeat(
    db: Session,
    *,
    run_id: int,
    worker_id: Optional[str],
    lease_seconds: int,
    heartbeat_interval_seconds: int,
    stats: Optional[MvpRunHeartbeatStats],
):
    last_renewed_at: Optional[datetime] = None
    safe_interval = max(1, int(heartbeat_interval_seconds))

    def heartbeat(*, force: bool = False, note: str = "") -> bool:
        nonlocal last_renewed_at
        if not worker_id:
            return False
        now = datetime.utcnow()
        if not force and last_renewed_at is not None and (now - last_renewed_at).total_seconds() < safe_interval:
            return False
        renewed = renew_mvp_run_claim_for_worker(db, run_id, worker_id, lease_seconds=lease_seconds)
        last_renewed_at = renewed.heartbeat_at or now
        worker = get_mvp_worker_status(db, worker_id)
        if worker is not None:
            metadata = {"active_run_job_id": run_id, "heartbeat_note": note, "lease_seconds": lease_seconds}
            mark_mvp_worker_heartbeat(db, worker, status="running", last_run_job_id=run_id, metadata_json=json.dumps(metadata, sort_keys=True))
        if stats is not None:
            stats.renewal_count += 1
            stats.last_renewed_at = last_renewed_at
        return True

    return heartbeat


def _build_mvp_run_cancel_checker(db: Session, run_id: int):
    def should_stop() -> bool:
        run = get_mvp_run_job(db, run_id)
        return bool(run and is_mvp_run_cancel_requested(run))

    return should_stop


def _build_mvp_run_progress_writer(db: Session, run_id: int):
    def on_progress(snapshot: MvpRunProgressSnapshot) -> None:
        run = get_mvp_run_job(db, run_id)
        if run is None:
            return
        snapshot = snapshot.model_copy(update={"run_id": run_id, "status": run.status})
        save_mvp_run_progress(
            db,
            run,
            snapshot_json=snapshot.model_dump_json(),
            current_chunk_index=snapshot.current_chunk_index,
            processed_chunks_count=snapshot.processed_chunks_count,
        )

    return on_progress


def _emit_mvp_run_progress(
    on_progress,
    *,
    run_id: int,
    batch_id: int,
    status: str,
    payload: MvpRunUntilLimitRequest,
    current_chunk_index: int,
    processed_chunks_count: int,
    current: BatchSolveRead,
    iterations: List[MvpRunChunkIteration],
    stopped_reason: Optional[str],
    last_note: Optional[str],
) -> None:
    if on_progress is None:
        return
    last_iteration = iterations[-1] if iterations else None
    last_chunk = None
    if last_iteration is not None:
        last_chunk = MvpRunProgressChunk(
            index=last_iteration.index,
            processed_count=last_iteration.processed_count,
            done_delta=last_iteration.done_delta,
            failed_delta=last_iteration.failed_delta,
            queued_after=last_iteration.queued_after,
            failed_after=last_iteration.failed_after,
            progress_percent_after=last_iteration.progress_percent_after,
            note=last_iteration.note,
        )
    snapshot = MvpRunProgressSnapshot(
        run_id=run_id,
        batch_id=batch_id,
        status=status,
        current_chunk_index=max(0, current_chunk_index),
        processed_chunks_count=max(0, processed_chunks_count),
        requested_max_chunks=payload.max_chunks,
        requested_max_items_per_chunk=payload.max_items_per_chunk,
        total_processed_count=sum(item.processed_count for item in iterations),
        total_done_delta=sum(item.done_delta for item in iterations),
        total_failed_delta=sum(item.failed_delta for item in iterations),
        queued_after=current.queued_count,
        failed_after=current.failed_count,
        stopped_reason=stopped_reason,
        last_note=last_note,
        last_chunk=last_chunk,
        updated_at=datetime.utcnow(),
    )
    on_progress(snapshot)


def parse_mvp_run_result(result_json: Optional[str]) -> Optional[MvpRunUntilLimitResponse]:
    if not result_json:
        return None
    return MvpRunUntilLimitResponse.model_validate_json(result_json)


def parse_mvp_run_progress(run) -> Optional[MvpRunProgressSnapshot]:
    progress_json = getattr(run, "progress_json", None)
    if not progress_json:
        return None
    try:
        return MvpRunProgressSnapshot.model_validate_json(progress_json)
    except ValidationError:
        return None


def run_mvp_batch_until_limit(db: Session, batch, payload: MvpRunUntilLimitRequest, heartbeat=None, should_stop=None, on_progress=None) -> MvpRunUntilLimitResponse:
    if payload.max_chunks * payload.max_items_per_chunk > 250:
        raise ValueError("max_chunks * max_items_per_chunk must be <= 250")

    pack, warnings = _resolve_mvp_pack_for_batch(db, batch)
    coverage_before = _build_mvp_coverage_payload(db)
    before_run = BatchSolveRead.model_validate(get_batch_solve_job(db, batch.id) or batch)

    if payload.dry_run:
        planned_items = min(before_run.queued_count, payload.max_chunks * payload.max_items_per_chunk)
        planned_chunks = 0 if planned_items <= 0 else min(payload.max_chunks, (planned_items + payload.max_items_per_chunk - 1) // payload.max_items_per_chunk)
        dry_warnings = list(warnings)
        if planned_items == 0:
            dry_warnings.append("No queued MVP batch items are available for this run plan.")
        return MvpRunUntilLimitResponse(
            scope_id=MVP_SCOPE_ID,
            dry_run=True,
            batch=before_run,
            pack=SpotPackRead.model_validate(pack),
            requested_max_chunks=payload.max_chunks,
            requested_max_items_per_chunk=payload.max_items_per_chunk,
            coverage_before=_mvp_coverage_summary(coverage_before),
            coverage_after=_mvp_coverage_summary(coverage_before),
            stopped_reason="dry_run",
            warnings=dry_warnings,
            next_step=f"Dry-run complete. A real run can process up to {planned_items} items across {planned_chunks} chunks.",
        )

    iterations: List[MvpRunChunkIteration] = []
    stopped_reason = "max_chunks_reached"
    current = before_run
    _emit_mvp_run_progress(
        on_progress,
        run_id=0,
        batch_id=batch.id,
        status="running",
        payload=payload,
        current_chunk_index=0,
        processed_chunks_count=0,
        current=current,
        iterations=iterations,
        stopped_reason=None,
        last_note="Run started.",
    )
    for index in range(1, payload.max_chunks + 1):
        if should_stop is not None and should_stop():
            stopped_reason = "cancel_requested"
            break
        if payload.stop_when_queue_empty and current.queued_count <= 0:
            stopped_reason = "queue_empty"
            break
        _emit_mvp_run_progress(
            on_progress,
            run_id=0,
            batch_id=batch.id,
            status="running",
            payload=payload,
            current_chunk_index=index,
            processed_chunks_count=len(iterations),
            current=current,
            iterations=iterations,
            stopped_reason=None,
            last_note=f"Starting chunk {index}.",
        )
        if heartbeat is not None:
            heartbeat(force=True, note=f"before_chunk_{index}")
        request = BatchSolveRunRequest(
            max_items=payload.max_items_per_chunk,
            retry_failed=payload.retry_failed,
            stop_on_error=payload.stop_on_error,
        )
        updated = run_batch_solve(db, current.id, request, worker_id="mvp-run-worker")
        if heartbeat is not None:
            heartbeat(force=True, note=f"after_chunk_{index}")
        after = BatchSolveRead.model_validate(updated)
        processed = max(0, (after.done_count + after.failed_count) - (current.done_count + current.failed_count))
        iteration = MvpRunChunkIteration(
            index=index,
            batch_id=after.id,
            processed_count=processed,
            done_delta=after.done_count - current.done_count,
            failed_delta=after.failed_count - current.failed_count,
            queued_delta=after.queued_count - current.queued_count,
            skipped_delta=after.skipped_count - current.skipped_count,
            queued_after=after.queued_count,
            failed_after=after.failed_count,
            progress_percent_after=after.progress_percent,
        )
        iterations.append(iteration)
        current = after
        _emit_mvp_run_progress(
            on_progress,
            run_id=0,
            batch_id=batch.id,
            status="running",
            payload=payload,
            current_chunk_index=index,
            processed_chunks_count=len(iterations),
            current=current,
            iterations=iterations,
            stopped_reason=None,
            last_note=f"Finished chunk {index}.",
        )
        if should_stop is not None and should_stop():
            stopped_reason = "cancel_requested"
            iteration.stopped_after_iteration = True
            iteration.note = "MVP run job cancellation was requested after this chunk."
            break
        if processed == 0:
            stopped_reason = "no_progress"
            iteration.stopped_after_iteration = True
            iteration.note = "No items were processed in this chunk."
            break
        if payload.stop_on_error and iteration.failed_delta > 0:
            stopped_reason = "error"
            iteration.stopped_after_iteration = True
            iteration.note = "Failed items appeared and stop_on_error is enabled."
            break
        if payload.stop_when_queue_empty and current.queued_count <= 0:
            stopped_reason = "queue_empty"
            iteration.stopped_after_iteration = True
            iteration.note = "Queue is empty after this chunk."
            break

    refreshed = BatchSolveRead.model_validate(get_batch_solve_job(db, batch.id) or current)
    coverage_after = _build_mvp_coverage_payload(db)
    _emit_mvp_run_progress(
        on_progress,
        run_id=0,
        batch_id=batch.id,
        status="running",
        payload=payload,
        current_chunk_index=min(payload.max_chunks, len(iterations) + (0 if stopped_reason in {"queue_empty", "cancel_requested"} else 1)),
        processed_chunks_count=len(iterations),
        current=refreshed,
        iterations=iterations,
        stopped_reason=stopped_reason,
        last_note=f"Run stopped: {stopped_reason}.",
    )
    return MvpRunUntilLimitResponse(
        scope_id=MVP_SCOPE_ID,
        dry_run=False,
        batch=refreshed,
        pack=SpotPackRead.model_validate(pack),
        requested_max_chunks=payload.max_chunks,
        requested_max_items_per_chunk=payload.max_items_per_chunk,
        iterations=iterations,
        total_processed_count=sum(item.processed_count for item in iterations),
        total_done_delta=sum(item.done_delta for item in iterations),
        total_failed_delta=sum(item.failed_delta for item in iterations),
        total_queued_delta=sum(item.queued_delta for item in iterations),
        total_skipped_delta=sum(item.skipped_delta for item in iterations),
        coverage_before=_mvp_coverage_summary(coverage_before),
        coverage_after=_mvp_coverage_summary(coverage_after),
        stopped_reason=stopped_reason,
        warnings=warnings,
        next_step=_mvp_batch_next_step(refreshed),
    )


def _build_mvp_coverage_payload(db: Session) -> Dict[str, Any]:
    configs_by_id = {config.config_id: config for config in list_solver_config_versions(db)}
    return build_mvp_coverage(list_spot_definitions(db), list_solution_records(db), configs_by_id)


def _resolve_mvp_pack_for_batch(db: Session, batch) -> tuple:
    batch_items = list_batch_solve_items(db, batch.id)
    batch_spot_ids = {item.spot_id for item in batch_items}
    if not batch_spot_ids:
        raise ValueError("Batch has no items")
    candidates = []
    for pack in list_spot_packs(db):
        if pack.config_id != batch.config_id:
            continue
        pack_items = list_spot_pack_items(db, pack.pack_id)
        pack_spot_ids = {item.spot_id for item in pack_items}
        if batch_spot_ids and batch_spot_ids.issubset(pack_spot_ids):
            candidates.append((pack, pack_items, len(batch_spot_ids) == len(pack_spot_ids)))
    if not candidates:
        raise ValueError("Batch is not linked to an MVP spot pack")
    candidates.sort(key=lambda item: (not item[2], item[0].created_at))
    pack, pack_items, _ = candidates[0]
    warnings = _validate_mvp_pack(db, pack, pack_items)
    return pack, warnings


def _validate_mvp_pack(db: Session, pack, pack_items) -> List[str]:
    if pack.position_family != "BTN_vs_BB" or pack.street != "flop":
        raise ValueError("Batch pack is outside MVP position/street scope")
    try:
        params = json.loads(pack.generation_params_json or "{}")
    except json.JSONDecodeError as exc:
        raise ValueError("Batch pack has invalid generation params") from exc
    if params.get("action_line_template_id") != "flop_probe_check_to_ip":
        raise ValueError("Batch pack is outside MVP action-line scope")
    stack_bb = float(params.get("stack_bb") or 0)
    if stack_bb not in {30.0, 40.0}:
        raise ValueError("Batch pack is outside MVP stack buckets")

    total = 0
    in_scope = 0
    warnings: List[str] = []
    for item in pack_items:
        spot = get_spot_definition(db, item.spot_id)
        if spot is None:
            warnings.append(f"Pack item references missing spot {item.spot_id}.")
            continue
        total += 1
        try:
            situation = PokerSituation.model_validate_json(spot.situation_json)
        except ValidationError:
            continue
        if evaluate_mvp_situation(situation).in_scope:
            in_scope += 1
    if total == 0:
        raise ValueError("Batch pack has no readable spot definitions")
    if in_scope / total < 0.8:
        raise ValueError("Batch pack does not contain enough MVP-scope spots")
    if in_scope != total:
        warnings.append(f"{total - in_scope} pack spots are outside strict MVP scope.")
    return warnings


def _mvp_coverage_summary(coverage: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "scope_id": coverage.get("scope_id", MVP_SCOPE_ID),
        "covered_cells": coverage.get("covered_cells", 0),
        "missing_cells": coverage.get("missing_cells", 0),
        "exact_ready_cells": coverage.get("exact_ready_cells", 0),
        "coverage_percent": coverage.get("coverage_percent", 0.0),
        "exact_ready_percent": coverage.get("exact_ready_percent", 0.0),
    }


def _mvp_batch_next_step(batch) -> str:
    if batch.queued_count > 0:
        return "Run another MVP chunk until queued_count reaches 0."
    if batch.failed_count > 0:
        return "Inspect failures or run with retry_failed=true after fixing the cause."
    return "Re-check /mvp/coverage and /mvp/readiness; this batch has no queued items."


def _mvp_run_recovery_reason(run, now: datetime, max_age_seconds: int) -> tuple[str, Optional[float]]:
    timestamps = [item for item in [run.heartbeat_at, run.claim_expires_at, run.started_at, run.claimed_at] if item is not None]
    age_seconds = (now - min(timestamps)).total_seconds() if timestamps else None
    if run.status == "queued":
        return "queued claim expired", age_seconds
    if run.claim_expires_at is not None and run.claim_expires_at < now:
        return "running claim expired", age_seconds
    if run.heartbeat_at is not None and (now - run.heartbeat_at).total_seconds() >= max_age_seconds:
        return "running heartbeat stale", age_seconds
    if run.heartbeat_at is None:
        return "running without heartbeat is stale", age_seconds
    return "running job selected for recovery", age_seconds


def _error_message(exc: Exception) -> str:
    detail = getattr(exc, "detail", None)
    return str(detail if detail is not None else exc)
