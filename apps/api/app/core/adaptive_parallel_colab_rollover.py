from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Iterable, Optional

from sqlalchemy.orm import Session

from app.core.adaptive_parallel_colab_plan import prepare_adaptive_parallel_colab_plan
from app.core.parallel_colab_plan import _load_plan, ingest_parallel_colab_plan
from app.core.parallel_colab_rollover import _validate_complete_lane_results


def rollover_adaptive_parallel_colab_plan(
    db: Session,
    *,
    directory: Path,
    archive_dir: Path,
    current_plan_path: Path,
    next_plan_id: str,
    batch_ids: Optional[Iterable[int]] = None,
    lease_minutes: int = 360,
) -> Dict[str, Any]:
    current_plan = _load_plan(current_plan_path)
    missing_results = [
        lane["expected_result_file"]
        for lane in current_plan["lanes"]
        if not (directory / lane["expected_result_file"]).exists()
    ]
    if missing_results:
        raise ValueError(
            "Current parallel Colab plan is incomplete; missing result files: "
            + ", ".join(missing_results)
        )
    invalid_results = _validate_complete_lane_results(current_plan, directory)
    if invalid_results:
        raise ValueError(
            "Current parallel Colab plan has incomplete or mismatched result files: "
            + "; ".join(invalid_results)
        )

    imported = ingest_parallel_colab_plan(db, directory, current_plan_path, archive_dir)
    failed_count = sum(int(lane.get("import", {}).get("failed_count", 0)) for lane in imported["lanes"])
    if failed_count:
        raise ValueError(
            f"Current parallel Colab plan imported with {failed_count} failed tasks; "
            "review failures before reserving the next wave."
        )

    next_plan = prepare_adaptive_parallel_colab_plan(
        db,
        directory=directory,
        archive_dir=archive_dir,
        plan_id=next_plan_id,
        lane_count=int(current_plan["lane_count"]),
        hours=float(current_plan["requested_hours"]),
        workers=int(current_plan["workers_per_lane"]),
        utilization=float(current_plan["utilization"]),
        lease_minutes=lease_minutes,
        batch_ids=batch_ids,
    )
    return {
        "schema": "pokerbot.adaptive-parallel-colab-rollover.v1",
        "completed_plan_id": current_plan["plan_id"],
        "next_plan_id": next_plan["plan"]["plan_id"],
        "import": imported,
        "next": next_plan,
    }
