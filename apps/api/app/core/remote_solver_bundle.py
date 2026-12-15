from __future__ import annotations

import json
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta
from pathlib import Path
from time import monotonic
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.core.solver_quality import attach_quality_metadata
from app.db.models import BatchSolveItem
from app.db.repositories import (
    acquire_next_batch_item,
    create_or_update_solution_record,
    get_batch_solve_job,
    get_solver_config_version,
    get_spot_definition,
    mark_batch_finished,
    mark_batch_item_done,
    mark_batch_item_failed,
    mark_batch_running,
    refresh_batch_counts,
)
from app.models.schemas import DecisionAnalysis, PokerSituation, SolverSettings


BUNDLE_SCHEMA = "pokerbot.remote-solver-bundle.v1"
RESULT_SCHEMA = "pokerbot.remote-solver-result.v1"
SOLVER_EXPORTER_REVISION = "phase215-descendant-reach-v1"


def export_remote_solver_bundle(
    db: Session,
    batch_id: int,
    target_path: Path,
    *,
    max_items: int = 100,
    worker_id: Optional[str] = None,
    lease_minutes: int = 240,
) -> Dict[str, Any]:
    batch = get_batch_solve_job(db, batch_id)
    if batch is None:
        raise ValueError(f"Batch not found: {batch_id}")
    config = get_solver_config_version(db, batch.config_id)
    if config is None:
        raise ValueError(f"Solver config not found: {batch.config_id}")

    bundle_id = f"remote_{uuid.uuid4().hex}"
    worker_id = worker_id or bundle_id
    lease_expires_at = datetime.utcnow() + timedelta(minutes=lease_minutes)
    mark_batch_running(db, batch)
    tasks = []
    for _ in range(max_items):
        item = acquire_next_batch_item(db, batch, worker_id, refresh_counts=False)
        if item is None:
            break
        item.heartbeat_at = lease_expires_at
        db.commit()
        spot = get_spot_definition(db, item.spot_id)
        if spot is None:
            mark_batch_item_failed(db, item, f"Spot not found during remote export: {item.spot_id}")
            continue
        tasks.append(
            {
                "item_id": item.id,
                "batch_id": item.batch_id,
                "spot_id": item.spot_id,
                "solution_id": item.solution_id,
                "situation": json.loads(spot.situation_json),
                "settings": json.loads(config.settings_json),
            }
        )
    refresh_batch_counts(db, batch.id)

    payload = {
        "schema": BUNDLE_SCHEMA,
        "solver_exporter_revision": SOLVER_EXPORTER_REVISION,
        "bundle_id": bundle_id,
        "created_at": datetime.utcnow().isoformat() + "Z",
        "batch_id": batch.id,
        "config_id": batch.config_id,
        "worker_id": worker_id,
        "lease_expires_at": lease_expires_at.isoformat() + "Z",
        "task_count": len(tasks),
        "tasks": tasks,
    }
    target_path.parent.mkdir(parents=True, exist_ok=True)
    target_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return payload


def import_remote_solver_results(db: Session, result_path: Path) -> Dict[str, Any]:
    payload = json.loads(result_path.read_text(encoding="utf-8"))
    if payload.get("schema") != RESULT_SCHEMA:
        raise ValueError(f"Unsupported remote result schema: {payload.get('schema')}")
    _require_current_exporter_revision(payload, artifact="Remote result")
    batch_id = int(payload["batch_id"])
    batch = get_batch_solve_job(db, batch_id)
    if batch is None:
        raise ValueError(f"Batch not found: {batch_id}")
    if payload.get("config_id") != batch.config_id:
        raise ValueError("Remote result config_id does not match the batch.")

    imported_count = 0
    failed_count = 0
    skipped_count = 0
    for result in payload.get("results", []):
        item = db.get(BatchSolveItem, int(result["item_id"]))
        if item is None or item.batch_id != batch_id:
            raise ValueError(f"Remote result item is not part of batch {batch_id}: {result.get('item_id')}")
        if item.spot_id != result.get("spot_id") or item.solution_id != result.get("solution_id"):
            raise ValueError(f"Remote result identity mismatch for item: {item.id}")
        if item.status == "done":
            skipped_count += 1
            continue
        if result.get("status") != "done":
            mark_batch_item_failed(db, item, str(result.get("error") or "Remote solver failed."))
            failed_count += 1
            continue
        situation_row = get_spot_definition(db, item.spot_id)
        if situation_row is None:
            mark_batch_item_failed(db, item, f"Spot not found during remote import: {item.spot_id}")
            failed_count += 1
            continue
        situation = PokerSituation.model_validate_json(situation_row.situation_json)
        analysis = DecisionAnalysis.model_validate(result["analysis"])
        analysis = attach_quality_metadata(analysis, situation)
        create_or_update_solution_record(db, item.spot_id, batch.config_id, analysis)
        mark_batch_item_done(db, item)
        imported_count += 1

    mark_batch_finished(db, batch)
    return {
        "schema": RESULT_SCHEMA,
        "bundle_id": payload.get("bundle_id"),
        "batch_id": batch_id,
        "imported_count": imported_count,
        "failed_count": failed_count,
        "skipped_count": skipped_count,
    }


def release_remote_solver_bundle(db: Session, bundle_path: Path) -> Dict[str, Any]:
    payload = json.loads(bundle_path.read_text(encoding="utf-8"))
    if payload.get("schema") != BUNDLE_SCHEMA:
        raise ValueError(f"Unsupported remote bundle schema: {payload.get('schema')}")
    batch_id = int(payload["batch_id"])
    batch = get_batch_solve_job(db, batch_id)
    if batch is None:
        raise ValueError(f"Batch not found: {batch_id}")

    released_count = 0
    skipped_count = 0
    for task in payload.get("tasks", []):
        item = db.get(BatchSolveItem, int(task["item_id"]))
        if item is None or item.batch_id != batch_id:
            raise ValueError(f"Remote bundle item is not part of batch {batch_id}: {task.get('item_id')}")
        if item.status != "running" or item.worker_id != payload.get("worker_id"):
            skipped_count += 1
            continue
        item.status = "queued"
        item.worker_id = None
        item.locked_at = None
        item.heartbeat_at = None
        item.started_at = None
        item.finished_at = None
        item.error = "Remote bundle reservation released by operator."
        released_count += 1
    db.commit()
    refresh_batch_counts(db, batch_id)
    return {
        "schema": BUNDLE_SCHEMA,
        "bundle_id": payload.get("bundle_id"),
        "batch_id": batch_id,
        "released_count": released_count,
        "skipped_count": skipped_count,
    }


def solve_remote_bundle(bundle_path: Path, result_path: Path, *, adapter, workers: int = 1, progress_callback=None) -> Dict[str, Any]:
    payload = json.loads(bundle_path.read_text(encoding="utf-8"))
    if payload.get("schema") != BUNDLE_SCHEMA:
        raise ValueError(f"Unsupported remote bundle schema: {payload.get('schema')}")
    _require_current_exporter_revision(payload, artifact="Remote bundle")

    tasks = payload.get("tasks", [])
    safe_workers = max(1, int(workers))
    solve_started_at = datetime.utcnow()
    solve_started = monotonic()

    def solve_task(task):
        started_at = datetime.utcnow()
        started = monotonic()
        try:
            situation = PokerSituation.model_validate(task["situation"])
            settings = SolverSettings.model_validate(task["settings"])
            analysis = attach_quality_metadata(adapter.solve(situation, settings), situation)
            result = {
                "item_id": task["item_id"],
                "spot_id": task["spot_id"],
                "solution_id": task["solution_id"],
                "status": "done",
                "analysis": analysis.model_dump(mode="json"),
            }
        except Exception as exc:
            result = {
                "item_id": task["item_id"],
                "spot_id": task["spot_id"],
                "solution_id": task["solution_id"],
                "status": "failed",
                "error": str(exc),
            }
        result["started_at"] = started_at.isoformat() + "Z"
        result["finished_at"] = datetime.utcnow().isoformat() + "Z"
        result["duration_seconds"] = round(monotonic() - started, 3)
        return result

    def report_progress(completed_count, result):
        if progress_callback is not None:
            progress_callback(completed_count, len(tasks), result)

    if safe_workers == 1:
        results = []
        for task in tasks:
            task_result = solve_task(task)
            results.append(task_result)
            report_progress(len(results), task_result)
    else:
        with ThreadPoolExecutor(max_workers=safe_workers) as executor:
            results = [None] * len(tasks)
            futures = {executor.submit(solve_task, task): index for index, task in enumerate(tasks)}
            completed_count = 0
            for future in as_completed(futures):
                task_result = future.result()
                results[futures[future]] = task_result
                completed_count += 1
                report_progress(completed_count, task_result)

    result = {
        "schema": RESULT_SCHEMA,
        "solver_exporter_revision": payload["solver_exporter_revision"],
        "bundle_id": payload["bundle_id"],
        "batch_id": payload["batch_id"],
        "config_id": payload["config_id"],
        "created_at": datetime.utcnow().isoformat() + "Z",
        "solve_started_at": solve_started_at.isoformat() + "Z",
        "solve_duration_seconds": round(monotonic() - solve_started, 3),
        "workers": safe_workers,
        "result_count": len(results),
        "done_count": len([item for item in results if item["status"] == "done"]),
        "failed_count": len([item for item in results if item["status"] == "failed"]),
        "results": results,
    }
    result_path.parent.mkdir(parents=True, exist_ok=True)
    result_path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    return result


def _require_current_exporter_revision(payload: Dict[str, Any], *, artifact: str) -> None:
    revision = payload.get("solver_exporter_revision")
    if revision != SOLVER_EXPORTER_REVISION:
        raise ValueError(
            f"{artifact} exporter revision is not current: {revision!r}. "
            f"Expected {SOLVER_EXPORTER_REVISION!r}; release or discard this artifact."
        )
