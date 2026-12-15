from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any, Dict

from sqlalchemy.orm import Session

from app.core.remote_solver_bundle import RESULT_SCHEMA, import_remote_solver_results


def ingest_colab_result(db: Session, result_path: Path, archive_dir: Path) -> Dict[str, Any]:
    payload = json.loads(result_path.read_text(encoding="utf-8"))
    if payload.get("schema") != RESULT_SCHEMA:
        raise ValueError(f"Unsupported remote result schema: {payload.get('schema')}")
    bundle_id = str(payload["bundle_id"])
    imported = import_remote_solver_results(db, result_path)
    archive_dir.mkdir(parents=True, exist_ok=True)
    archived_path = archive_dir / f"{bundle_id}.json"
    shutil.copy2(result_path, archived_path)
    return {**imported, "archived_path": str(archived_path)}
