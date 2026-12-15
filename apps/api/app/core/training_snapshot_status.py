from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import SolutionRecord


def build_training_snapshot_status(db: Session, manifest_path: Path) -> Dict[str, Any]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    invalidation_path = training_snapshot_invalidation_path(manifest_path)
    invalidation = json.loads(invalidation_path.read_text(encoding="utf-8")) if invalidation_path.exists() else None
    snapshot_rows = int(manifest.get("row_count") or 0)
    database_rows = int(
        db.scalar(
            select(func.count())
            .select_from(SolutionRecord)
            .where(
                SolutionRecord.status == "done",
                SolutionRecord.quality_status == "validated",
                SolutionRecord.ev_source == "texas_solver_action_evs",
            )
        )
        or 0
    )
    gap = database_rows - snapshot_rows
    return {
        "schema": "pokerbot.training-snapshot-status.v1",
        "status": "invalidated" if invalidation else ("current" if gap == 0 else ("snapshot_behind_database" if gap > 0 else "snapshot_ahead_of_database")),
        "database_validated_real_rows": database_rows,
        "snapshot_rows": snapshot_rows,
        "row_gap": gap,
        "snapshot_created_at": manifest.get("created_at"),
        "snapshot_output": manifest.get("output"),
        "invalidation": invalidation,
    }


def training_snapshot_invalidation_path(manifest_path: Path) -> Path:
    suffix = ".manifest.json"
    name = manifest_path.name
    return manifest_path.with_name(name[: -len(suffix)] + ".invalidated.json") if name.endswith(suffix) else manifest_path.with_suffix(".invalidated.json")


def clear_training_snapshot_invalidation(manifest_path: Path) -> bool:
    invalidation_path = training_snapshot_invalidation_path(manifest_path)
    if not invalidation_path.exists():
        return False
    invalidation_path.unlink()
    return True
