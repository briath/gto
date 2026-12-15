from __future__ import annotations

import json
import math
import statistics
from pathlib import Path
from typing import Any, Dict, List

from app.core.remote_solver_bundle import RESULT_SCHEMA, SOLVER_EXPORTER_REVISION


def build_colab_performance_report(
    archive_dir: Path,
    *,
    hours: float = 2.0,
    workers: int = 2,
    utilization: float = 0.85,
    fallback_seconds_per_item: float = 150.0,
) -> Dict[str, Any]:
    if hours <= 0 or workers <= 0 or not 0 < utilization <= 1 or fallback_seconds_per_item <= 0:
        raise ValueError("hours, workers, utilization, and fallback_seconds_per_item must be positive")

    samples: List[Dict[str, Any]] = []
    for path in sorted(archive_dir.glob("*.json")):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if payload.get("schema") != RESULT_SCHEMA:
            continue
        if payload.get("solver_exporter_revision") != SOLVER_EXPORTER_REVISION:
            continue
        result_count = int(payload.get("result_count") or len(payload.get("results", [])))
        done_count = int(payload.get("done_count") or 0)
        failed_count = int(payload.get("failed_count") or 0)
        solve_seconds = float(payload.get("solve_duration_seconds") or 0)
        sample_workers = int(payload.get("workers") or 1)
        if result_count <= 0 or done_count != result_count or failed_count or solve_seconds <= 0:
            continue
        samples.append(
            {
                "file": path.name,
                "bundle_id": payload.get("bundle_id"),
                "result_count": result_count,
                "workers": sample_workers,
                "solve_duration_seconds": solve_seconds,
                "cpu_seconds_per_item": solve_seconds * sample_workers / result_count,
                "wall_seconds_per_item": solve_seconds / result_count,
            }
        )

    observed = [sample["cpu_seconds_per_item"] for sample in samples]
    median_seconds = statistics.median(observed) if observed else fallback_seconds_per_item
    conservative_seconds = max(fallback_seconds_per_item, median_seconds)
    recommended_items = max(1, math.floor(hours * 3600 * workers / conservative_seconds * utilization))
    return {
        "schema": "pokerbot.colab-performance-report.v1",
        "solver_exporter_revision": SOLVER_EXPORTER_REVISION,
        "sample_count": len(samples),
        "samples": samples,
        "median_cpu_seconds_per_item": round(median_seconds, 3),
        "conservative_cpu_seconds_per_item": round(conservative_seconds, 3),
        "recommendation": {
            "hours": hours,
            "workers": workers,
            "utilization": utilization,
            "items_per_lane": recommended_items,
            "estimated_lane_hours": round(recommended_items * conservative_seconds / workers / 3600, 2),
        },
    }
