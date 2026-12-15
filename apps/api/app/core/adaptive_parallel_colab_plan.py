from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Iterable, Optional

from sqlalchemy.orm import Session

from app.core.colab_performance import build_colab_performance_report
from app.core.parallel_colab_plan import prepare_parallel_colab_plan


def prepare_adaptive_parallel_colab_plan(
    db: Session,
    *,
    directory: Path,
    archive_dir: Path,
    plan_id: str,
    lane_count: int,
    hours: float = 2.0,
    workers: int = 2,
    utilization: float = 0.85,
    fallback_seconds_per_item: float = 150.0,
    lease_minutes: int = 360,
    batch_ids: Optional[Iterable[int]] = None,
) -> Dict[str, Any]:
    performance = build_colab_performance_report(
        archive_dir,
        hours=hours,
        workers=workers,
        utilization=utilization,
        fallback_seconds_per_item=fallback_seconds_per_item,
    )
    plan = prepare_parallel_colab_plan(
        db,
        directory,
        plan_id=plan_id,
        lane_count=lane_count,
        hours=hours,
        workers=workers,
        seconds_per_item=float(performance["conservative_cpu_seconds_per_item"]),
        utilization=utilization,
        lease_minutes=lease_minutes,
        batch_ids=batch_ids,
    )
    return {
        "schema": "pokerbot.adaptive-parallel-colab-plan.v1",
        "performance": performance,
        "plan": plan,
    }
