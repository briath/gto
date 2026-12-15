from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List

from sqlalchemy.orm import Session

from app.core.remote_solver_bundle import BUNDLE_SCHEMA, RESULT_SCHEMA, SOLVER_EXPORTER_REVISION
from app.core.remote_solver_bundle import release_remote_solver_bundle
from app.db.models import BatchSolveItem


def audit_remote_solver_directory(db: Session, directory: Path) -> Dict[str, Any]:
    payloads = [_read_json(path) for path in _json_paths(directory)]
    bundles = [(path, payload) for path, payload in payloads if payload.get("schema") == BUNDLE_SCHEMA]
    results_by_bundle = {
        str(payload.get("bundle_id")): (path, payload)
        for path, payload in payloads
        if payload.get("schema") == RESULT_SCHEMA
    }
    items = [_audit_bundle(db, path, payload, results_by_bundle.get(str(payload.get("bundle_id")))) for path, payload in bundles]
    return {
        "directory": str(directory),
        "bundle_count": len(items),
        "active_bundle_count": len([item for item in items if item["state"] == "active"]),
        "expired_bundle_count": len([item for item in items if item["state"] == "expired"]),
        "incompatible_artifact_count": len([item for item in items if item["state"].startswith("incompatible_")]),
        "ready_result_count": len([item for item in items if item["result_file"]]),
        "bundles": items,
    }


def reclaim_expired_remote_solver_bundles(
    db: Session,
    directory: Path,
    *,
    grace_minutes: int = 15,
) -> Dict[str, Any]:
    if grace_minutes < 0:
        raise ValueError("grace_minutes cannot be negative.")
    audit = audit_remote_solver_directory(db, directory)
    now = datetime.now(timezone.utc)
    reclaimed = []
    for bundle in audit["bundles"]:
        lease_expires_at = bundle.get("lease_expires_at")
        if bundle["state"] != "expired" or not lease_expires_at:
            continue
        if _parse_utc(lease_expires_at) + timedelta(minutes=grace_minutes) > now:
            continue
        release = release_remote_solver_bundle(db, Path(bundle["bundle_file"]))
        reclaimed.append({**bundle, "release": release})
    return {
        "schema": "pokerbot.expired-remote-bundle-reclaim.v1",
        "directory": str(directory),
        "grace_minutes": grace_minutes,
        "reclaimed_bundle_count": len(reclaimed),
        "released_task_count": sum(item["release"]["released_count"] for item in reclaimed),
        "bundles": reclaimed,
    }


def _audit_bundle(
    db: Session,
    path: Path,
    payload: Dict[str, Any],
    result_entry,
) -> Dict[str, Any]:
    tasks = payload.get("tasks", [])
    rows = [db.get(BatchSolveItem, int(task["item_id"])) for task in tasks]
    rows = [row for row in rows if row is not None]
    statuses = Counter(row.status for row in rows)
    reserved_count = len([row for row in rows if row.status == "running" and row.worker_id == payload.get("worker_id")])
    lease_expires_at = payload.get("lease_expires_at")
    expired = bool(lease_expires_at and _parse_utc(lease_expires_at) < datetime.now(timezone.utc))
    result_path, result_payload = result_entry if result_entry else (None, None)
    bundle_revision = payload.get("solver_exporter_revision")
    result_revision = result_payload.get("solver_exporter_revision") if result_payload else None
    if result_payload and result_revision != SOLVER_EXPORTER_REVISION:
        state = "incompatible_result"
    elif bundle_revision != SOLVER_EXPORTER_REVISION:
        state = "incompatible_bundle"
    elif result_payload:
        state = "result_ready"
    elif reserved_count and expired:
        state = "expired"
    elif reserved_count:
        state = "active"
    elif statuses.get("done", 0) == len(tasks):
        state = "completed_locally"
    else:
        state = "released_or_reclaimed"
    return {
        "bundle_file": str(path),
        "bundle_id": payload.get("bundle_id"),
        "batch_id": payload.get("batch_id"),
        "worker_id": payload.get("worker_id"),
        "task_count": len(tasks),
        "lease_expires_at": lease_expires_at,
        "lease_expired": expired,
        "state": state,
        "solver_exporter_revision": bundle_revision,
        "result_solver_exporter_revision": result_revision,
        "revision_compatible": bundle_revision == SOLVER_EXPORTER_REVISION and (not result_payload or result_revision == SOLVER_EXPORTER_REVISION),
        "db_statuses": dict(statuses),
        "reserved_count": reserved_count,
        "result_file": str(result_path) if result_path else None,
        "result_done_count": int(result_payload.get("done_count") or 0) if result_payload else 0,
        "result_failed_count": int(result_payload.get("failed_count") or 0) if result_payload else 0,
    }


def _read_json(path: Path):
    try:
        return path, json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return path, {}


def _json_paths(directory: Path) -> List[Path]:
    return sorted([*directory.glob("*.json"), *(directory / "archive").glob("*.json")])


def _parse_utc(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))
