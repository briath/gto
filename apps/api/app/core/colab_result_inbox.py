from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.core.colab_result_ingest import ingest_colab_result


def ingest_colab_result_inbox(
    db: Session,
    *,
    inbox_dir: Path,
    archive_dir: Path,
    pattern: str = "*.result.json",
) -> Dict[str, Any]:
    files = sorted(path for path in inbox_dir.glob(pattern) if path.is_file())
    results: List[Dict[str, Any]] = []
    for result_path in files:
        try:
            payload = json.loads(result_path.read_text(encoding="utf-8"))
            bundle_id = str(payload.get("bundle_id") or "")
            if bundle_id and (archive_dir / f"{bundle_id}.json").exists():
                results.append(
                    {
                        "file": result_path.name,
                        "status": "already_archived",
                        "bundle_id": bundle_id,
                    }
                )
                continue
            imported = ingest_colab_result(db, result_path, archive_dir)
            results.append(
                {
                    "file": result_path.name,
                    "status": "ingested",
                    "import": imported,
                }
            )
        except Exception as exc:
            db.rollback()
            results.append(
                {
                    "file": result_path.name,
                    "status": "rejected",
                    "error": str(exc),
                }
            )
    return {
        "schema": "pokerbot.colab-result-inbox.v1",
        "pattern": pattern,
        "file_count": len(files),
        "ingested_file_count": sum(result["status"] == "ingested" for result in results),
        "already_archived_file_count": sum(result["status"] == "already_archived" for result in results),
        "rejected_file_count": sum(result["status"] == "rejected" for result in results),
        "results": results,
    }
