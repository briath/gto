from __future__ import annotations

import json
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import SolutionRecord, SpotDefinition


DATASET_SCHEMA = "pokerbot.solver-training-dataset.v1"


def export_solver_training_dataset(
    db: Session,
    output_path: Path,
    *,
    quality_statuses: Iterable[str] = ("validated",),
    include_warning: bool = False,
) -> Dict[str, Any]:
    allowed_quality = set(quality_statuses)
    if include_warning:
        allowed_quality.add("warning")
    rows = db.execute(
        select(SolutionRecord, SpotDefinition)
        .join(SpotDefinition, SpotDefinition.spot_id == SolutionRecord.spot_id)
        .where(
            SolutionRecord.status == "done",
            SolutionRecord.ev_source == "texas_solver_action_evs",
            SolutionRecord.quality_status.in_(allowed_quality),
        )
        .order_by(SolutionRecord.solution_id)
    ).all()

    output_path.parent.mkdir(parents=True, exist_ok=True)
    quality_counts: Counter[str] = Counter()
    with output_path.open("w", encoding="utf-8", newline="\n") as handle:
        for solution, spot in rows:
            quality_counts[solution.quality_status or "unknown"] += 1
            handle.write(json.dumps(_dataset_row(solution, spot), ensure_ascii=False, separators=(",", ":")) + "\n")
    return {
        "schema": DATASET_SCHEMA,
        "created_at": datetime.utcnow().isoformat() + "Z",
        "output": str(output_path),
        "row_count": len(rows),
        "quality_statuses": sorted(allowed_quality),
        "quality_counts": dict(quality_counts),
    }


def _dataset_row(solution: SolutionRecord, spot: SpotDefinition) -> Dict[str, Any]:
    analysis = json.loads(solution.analysis_json)
    return {
        "schema": DATASET_SCHEMA,
        "spot_id": solution.spot_id,
        "solution_id": solution.solution_id,
        "config_id": solution.config_id,
        "quality_status": solution.quality_status,
        "ev_source": solution.ev_source,
        "situation": json.loads(spot.situation_json),
        "recommended_action": analysis.get("recommended_action"),
        "action_evaluations": analysis.get("action_evaluations", []),
        "metrics": analysis.get("metrics", {}),
    }
