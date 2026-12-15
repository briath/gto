from __future__ import annotations

import json
from typing import Dict, List

from app.core.spot_library import is_demo_solver_kind, is_real_solver_kind


def calculate_kb_coverage(pack_items, batch_items, solutions, configs=None) -> Dict[str, object]:
    batch_by_spot = {item.spot_id: item for item in batch_items}
    solutions_by_id = {solution.solution_id: solution for solution in solutions}
    configs_by_id = {config.config_id: config for config in configs or []}
    distributions = {
        "board_texture_distribution": {},
        "hero_bucket_distribution": {},
        "action_line_distribution": {},
        "range_profile_distribution": {},
        "quality_status_distribution": {},
        "solver_kind_distribution": {},
        "solver_source_distribution": {},
    }
    solved_count = 0
    failed_count = 0
    skipped_count = 0
    queued_count = 0
    running_count = 0

    for item in pack_items:
        tags = json.loads(item.tags_json)
        _count_many(distributions["board_texture_distribution"], tags.get("board", []))
        _count_many(distributions["hero_bucket_distribution"], tags.get("hero", []))
        _count_many(distributions["action_line_distribution"], tags.get("action_line", []))
        range_profile = tags.get("range_profile")
        if range_profile:
            _count_one(distributions["range_profile_distribution"], range_profile)

        batch_item = batch_by_spot.get(item.spot_id)
        status = batch_item.status if batch_item else "missing"
        if status == "done":
            solved_count += 1
        elif status == "failed":
            failed_count += 1
        elif status == "skipped":
            skipped_count += 1
        elif status == "running":
            running_count += 1
        else:
            queued_count += 1

        if batch_item:
            solution = solutions_by_id.get(batch_item.solution_id)
            quality = solution.quality_status if solution and solution.quality_status else "unknown"
            _count_one(distributions["quality_status_distribution"], quality)
            config = configs_by_id.get(solution.config_id) if solution else None
            solver_kind = config.solver_kind if config else "unknown"
            _count_one(distributions["solver_kind_distribution"], solver_kind)
            if is_real_solver_kind(solver_kind):
                _count_one(distributions["solver_source_distribution"], "real")
            elif is_demo_solver_kind(solver_kind):
                _count_one(distributions["solver_source_distribution"], "demo")
            else:
                _count_one(distributions["solver_source_distribution"], "unknown")

    total = len(pack_items)
    return {
        "planned_count": total,
        "solved_count": solved_count,
        "failed_count": failed_count,
        "skipped_count": skipped_count,
        "queued_count": queued_count,
        "running_count": running_count,
        "solved_percent": round((solved_count / total) * 100.0, 2) if total else 0.0,
        **distributions,
    }


def _count_many(target: Dict[str, int], values: List[str]) -> None:
    for value in values:
        _count_one(target, value)


def _count_one(target: Dict[str, int], value: str) -> None:
    target[value] = target.get(value, 0) + 1
