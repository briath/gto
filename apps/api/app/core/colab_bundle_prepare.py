from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

from sqlalchemy.orm import Session

from app.core.remote_bundle_audit import audit_remote_solver_directory
from app.core.remote_solver_bundle import export_remote_solver_bundle


def prepare_colab_bundle(
    db: Session,
    directory: Path,
    *,
    batch_id: int,
    output_name: str,
    worker_id: str,
    max_items: int = 50,
    lease_minutes: int = 1440,
    allow_concurrent: bool = False,
) -> Dict[str, Any]:
    report = audit_remote_solver_directory(db, directory)
    if report["expired_bundle_count"]:
        raise ValueError("Expired remote bundle reservations exist. Release or inspect them before preparing more cloud work.")
    if report["active_bundle_count"] and not allow_concurrent:
        raise ValueError("An active remote bundle already exists. Import, release, or explicitly allow concurrent cloud work.")
    output_path = directory / output_name
    if output_path.exists():
        raise ValueError(f"Remote bundle output already exists: {output_path}")
    return export_remote_solver_bundle(
        db,
        batch_id,
        output_path,
        max_items=max_items,
        worker_id=worker_id,
        lease_minutes=lease_minutes,
    )
