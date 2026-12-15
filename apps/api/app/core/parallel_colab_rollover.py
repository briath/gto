from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

from sqlalchemy.orm import Session

from app.core.parallel_colab_plan import (
    _load_plan,
    ingest_parallel_colab_plan,
    prepare_parallel_colab_plan,
)


def rollover_parallel_colab_plan(
    db: Session,
    *,
    directory: Path,
    archive_dir: Path,
    current_plan_path: Path,
    next_plan_id: str,
    batch_ids: Optional[Iterable[int]] = None,
    lease_minutes: int = 720,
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
    failed_count = sum(
        int(lane.get("import", {}).get("failed_count", 0))
        for lane in imported["lanes"]
    )
    if failed_count:
        raise ValueError(
            f"Current parallel Colab plan imported with {failed_count} failed tasks; "
            "review failures before reserving the next wave."
        )

    next_plan = prepare_parallel_colab_plan(
        db,
        directory,
        plan_id=next_plan_id,
        lane_count=int(current_plan["lane_count"]),
        hours=float(current_plan["requested_hours"]),
        workers=int(current_plan["workers_per_lane"]),
        seconds_per_item=float(current_plan["observed_seconds_per_item"]),
        utilization=float(current_plan["utilization"]),
        lease_minutes=lease_minutes,
        batch_ids=batch_ids,
    )
    return {
        "schema": "pokerbot.parallel-colab-rollover.v1",
        "completed_plan_id": current_plan["plan_id"],
        "next_plan_id": next_plan["plan_id"],
        "import": imported,
        "next_plan": next_plan,
    }


def _validate_complete_lane_results(plan: Dict[str, Any], directory: Path) -> List[str]:
    errors = []
    for lane in plan["lanes"]:
        bundle = json.loads((directory / lane["bundle_file"]).read_text(encoding="utf-8"))
        result = json.loads((directory / lane["expected_result_file"]).read_text(encoding="utf-8"))
        expected_ids = [int(task["item_id"]) for task in bundle.get("tasks", [])]
        result_ids = [int(item["item_id"]) for item in result.get("results", [])]
        if result.get("bundle_id") != bundle.get("bundle_id"):
            errors.append(f"{lane['lane_id']}: bundle_id mismatch")
        elif len(result_ids) != len(expected_ids):
            errors.append(f"{lane['lane_id']}: expected {len(expected_ids)} results, got {len(result_ids)}")
        elif len(set(result_ids)) != len(result_ids):
            errors.append(f"{lane['lane_id']}: duplicate item_id in result")
        elif set(result_ids) != set(expected_ids):
            errors.append(f"{lane['lane_id']}: result item_id set mismatch")
    return errors
