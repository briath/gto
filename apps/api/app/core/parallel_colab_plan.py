from __future__ import annotations

import json
import math
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

from sqlalchemy.orm import Session

from app.core.colab_bundle_prepare import prepare_colab_bundle
from app.core.colab_result_ingest import ingest_colab_result
from app.core.remote_bundle_audit import audit_remote_solver_directory
from app.core.remote_solver_bundle import release_remote_solver_bundle
from app.db.repositories import get_batch_solve_job, list_batch_solve_jobs


def estimate_lane_items(
    *,
    hours: float,
    workers: int,
    seconds_per_item: float,
    utilization: float,
) -> int:
    if hours <= 0 or workers <= 0 or seconds_per_item <= 0 or not 0 < utilization <= 1:
        raise ValueError("Hours, workers, seconds_per_item, and utilization must be positive; utilization cannot exceed 1.")
    return max(1, math.floor((hours * 3600 * workers / seconds_per_item) * utilization))


def prepare_parallel_colab_plan(
    db: Session,
    directory: Path,
    *,
    plan_id: str,
    lane_count: int,
    hours: float,
    workers: int,
    seconds_per_item: float,
    utilization: float = 0.9,
    lease_minutes: int = 720,
    batch_ids: Optional[Iterable[int]] = None,
) -> Dict[str, Any]:
    if lane_count <= 0:
        raise ValueError("lane_count must be positive.")
    items_per_lane = estimate_lane_items(
        hours=hours,
        workers=workers,
        seconds_per_item=seconds_per_item,
        utilization=utilization,
    )
    selected_batch_ids = _select_batch_ids(db, lane_count, items_per_lane, batch_ids)
    directory.mkdir(parents=True, exist_ok=True)
    plan_path = directory / f"{plan_id}.plan.json"
    if plan_path.exists():
        raise ValueError(f"Parallel Colab plan already exists: {plan_path}")

    lane_specs = []
    for index, batch_id in enumerate(selected_batch_ids, start=1):
        lane_id = f"{plan_id}_lane{index:02d}_batch{batch_id}"
        bundle_name = f"{lane_id}.json"
        result_name = f"{lane_id}.result.json"
        lane_specs.append((lane_id, batch_id, bundle_name, result_name))
    existing = [name for _, _, name, _ in lane_specs if (directory / name).exists()]
    if existing:
        raise ValueError(f"Parallel Colab bundle output already exists: {existing[0]}")

    lanes = []
    for lane_id, batch_id, bundle_name, result_name in lane_specs:
        payload = prepare_colab_bundle(
            db,
            directory,
            batch_id=batch_id,
            output_name=bundle_name,
            worker_id=lane_id,
            max_items=items_per_lane,
            lease_minutes=lease_minutes,
            allow_concurrent=True,
        )
        lanes.append(
            {
                "lane_id": lane_id,
                "batch_id": batch_id,
                "bundle_id": payload["bundle_id"],
                "bundle_file": bundle_name,
                "expected_result_file": result_name,
                "task_count": payload["task_count"],
                "workers": workers,
                "estimated_hours": round(payload["task_count"] * seconds_per_item / workers / 3600, 2),
                "lease_expires_at": payload["lease_expires_at"],
            }
        )
    plan = {
        "schema": "pokerbot.parallel-colab-plan.v1",
        "plan_id": plan_id,
        "created_at": datetime.utcnow().isoformat() + "Z",
        "worker_zip": "pokerbot_colab_worker.zip",
        "notebook": "notebooks/pokerbot_colab_solver_worker.ipynb",
        "lane_count": len(lanes),
        "requested_hours": hours,
        "workers_per_lane": workers,
        "observed_seconds_per_item": seconds_per_item,
        "utilization": utilization,
        "items_per_lane": items_per_lane,
        "lanes": lanes,
    }
    plan_path.write_text(json.dumps(plan, indent=2, ensure_ascii=False), encoding="utf-8")
    return {**plan, "plan_file": str(plan_path)}


def ingest_parallel_colab_plan(db: Session, directory: Path, plan_path: Path, archive_dir: Path) -> Dict[str, Any]:
    plan = _load_plan(plan_path)
    lanes = []
    for lane in plan["lanes"]:
        result_path = directory / lane["expected_result_file"]
        if not result_path.exists():
            lanes.append({**lane, "status": "missing_result"})
            continue
        imported = ingest_colab_result(db, result_path, archive_dir)
        lanes.append({**lane, "status": "ingested", "import": imported})
    return {"schema": plan["schema"], "plan_id": plan["plan_id"], "lanes": lanes}


def release_parallel_colab_plan(db: Session, directory: Path, plan_path: Path) -> Dict[str, Any]:
    plan = _load_plan(plan_path)
    lanes = []
    for lane in plan["lanes"]:
        released = release_remote_solver_bundle(db, directory / lane["bundle_file"])
        lanes.append({**lane, "release": released})
    return {"schema": plan["schema"], "plan_id": plan["plan_id"], "lanes": lanes}


def recover_partial_parallel_colab_plan(
    db: Session,
    directory: Path,
    plan_path: Path,
    archive_dir: Path,
) -> Dict[str, Any]:
    plan = _load_plan(plan_path)
    lanes = []
    for lane in plan["lanes"]:
        result_path = directory / lane["expected_result_file"]
        if result_path.exists():
            imported = ingest_colab_result(db, result_path, archive_dir)
            lanes.append({**lane, "status": "ingested", "import": imported})
            continue
        released = release_remote_solver_bundle(db, directory / lane["bundle_file"])
        lanes.append({**lane, "status": "released_missing_result", "release": released})
    return {
        "schema": "pokerbot.partial-parallel-colab-recovery.v1",
        "plan_id": plan["plan_id"],
        "ingested_lane_count": sum(lane["status"] == "ingested" for lane in lanes),
        "released_lane_count": sum(lane["status"] == "released_missing_result" for lane in lanes),
        "lanes": lanes,
    }


def status_parallel_colab_plan(db: Session, directory: Path, plan_path: Path) -> Dict[str, Any]:
    plan = _load_plan(plan_path)
    audit = audit_remote_solver_directory(db, directory)
    audited = {item["bundle_id"]: item for item in audit["bundles"]}
    lanes = []
    for lane in plan["lanes"]:
        result_path = directory / lane["expected_result_file"]
        lanes.append(
            {
                **lane,
                "bundle_state": (audited.get(lane["bundle_id"]) or {}).get("state", "missing_bundle"),
                "reserved_count": (audited.get(lane["bundle_id"]) or {}).get("reserved_count", 0),
                "result_downloaded": result_path.exists(),
            }
        )
    return {
        "schema": plan["schema"],
        "plan_id": plan["plan_id"],
        "lane_count": len(lanes),
        "downloaded_result_count": len([lane for lane in lanes if lane["result_downloaded"]]),
        "lanes": lanes,
    }


def _select_batch_ids(db: Session, lane_count: int, items_per_lane: int, batch_ids: Optional[Iterable[int]]) -> List[int]:
    if batch_ids:
        selected = list(batch_ids)
        if len(selected) != lane_count:
            raise ValueError("Pass exactly one batch_id per lane.")
    else:
        candidates = [
            batch
            for batch in list_batch_solve_jobs(db)
            if batch.queued_count >= items_per_lane and batch.status not in {"cancelled", "done", "failed", "warning", "paused"}
        ]
        candidates.sort(key=lambda batch: (batch.running_count > 0, batch.id))
        selected = [batch.id for batch in candidates[:lane_count]]
        if len(selected) != lane_count:
            raise ValueError(f"Not enough queued batches for {lane_count} parallel lanes of {items_per_lane} items.")
    for batch_id in selected:
        batch = get_batch_solve_job(db, batch_id)
        if batch is None:
            raise ValueError(f"Batch not found: {batch_id}")
        if batch.queued_count < items_per_lane:
            raise ValueError(f"Batch {batch_id} has only {batch.queued_count} queued items; need {items_per_lane}.")
    return selected


def _load_plan(plan_path: Path) -> Dict[str, Any]:
    payload = json.loads(plan_path.read_text(encoding="utf-8"))
    if payload.get("schema") != "pokerbot.parallel-colab-plan.v1":
        raise ValueError(f"Unsupported parallel Colab plan schema: {payload.get('schema')}")
    return payload
