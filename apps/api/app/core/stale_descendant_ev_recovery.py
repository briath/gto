from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Dict, Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import BatchSolveItem, SolutionRecord
from app.db.repositories import refresh_batch_counts


STALE_EV_SOURCE = "stale_descendant_node_evs"
STALE_REASON = "Requeued after descendant-node EV reach fix."


def parse_utc_cutoff(value: str) -> datetime:
    normalized = value.strip()
    if normalized.endswith("Z"):
        normalized = normalized[:-1] + "+00:00"
    parsed = datetime.fromisoformat(normalized)
    if parsed.tzinfo is None:
        return parsed
    return parsed.astimezone(timezone.utc).replace(tzinfo=None)


def recover_stale_descendant_evs(
    db: Session,
    *,
    before: datetime,
    apply: bool = False,
) -> Dict[str, Any]:
    stale_solutions = list(
        db.scalars(
            select(SolutionRecord)
            .where(
                SolutionRecord.status == "done",
                SolutionRecord.ev_source == "texas_solver_action_evs",
                SolutionRecord.node_path.is_not(None),
                SolutionRecord.node_path != "root",
                SolutionRecord.updated_at < before,
            )
            .order_by(SolutionRecord.updated_at)
        ).all()
    )
    solution_ids = [solution.solution_id for solution in stale_solutions]
    linked_items = _linked_resolvable_items(db, solution_ids)
    batch_ids = sorted({item.batch_id for item in linked_items})
    report = {
        "mode": "apply" if apply else "dry_run",
        "before": before.isoformat() + "Z",
        "stale_solution_count": len(stale_solutions),
        "requeued_item_count": len(linked_items),
        "affected_batch_ids": batch_ids,
        "sample_solution_ids": solution_ids[:10],
    }
    if not apply:
        return report

    for solution in stale_solutions:
        metadata = _analysis_metadata(solution.analysis_json)
        metadata["quality_status"] = "warning"
        metadata["ev_source"] = STALE_EV_SOURCE
        metadata["stale_reason"] = STALE_REASON
        metadata["needs_resolve"] = True
        solution.analysis_json = _replace_analysis_metadata(solution.analysis_json, metadata)
        solution.status = "stale"
        solution.quality_status = "warning"
        solution.ev_source = STALE_EV_SOURCE
        solution.error = STALE_REASON
        solution.updated_at = datetime.utcnow()
        solution.finished_at = None

    for item in linked_items:
        item.status = "queued"
        item.worker_id = None
        item.locked_at = None
        item.heartbeat_at = None
        item.started_at = None
        item.finished_at = None
        item.error = STALE_REASON

    db.commit()
    for batch_id in batch_ids:
        refresh_batch_counts(db, batch_id)
    return report


def _linked_resolvable_items(db: Session, solution_ids: Iterable[str]) -> list[BatchSolveItem]:
    values = list(solution_ids)
    if not values:
        return []
    return list(
        db.scalars(
            select(BatchSolveItem)
            .where(
                BatchSolveItem.solution_id.in_(values),
                BatchSolveItem.status.in_(("done", "skipped")),
            )
            .order_by(BatchSolveItem.id)
        ).all()
    )


def _analysis_metadata(analysis_json: str) -> Dict[str, Any]:
    payload = json.loads(analysis_json)
    metadata = payload.get("metadata")
    return dict(metadata) if isinstance(metadata, dict) else {}


def _replace_analysis_metadata(analysis_json: str, metadata: Dict[str, Any]) -> str:
    payload = json.loads(analysis_json)
    payload["metadata"] = metadata
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
