from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any, Dict

from app.core.training_dataset_export import DATASET_SCHEMA


def audit_solver_training_dataset(
    dataset_path: Path,
    split_dir: Path | None = None,
    *,
    include_shadow: bool = False,
) -> Dict[str, Any]:
    rows = [json.loads(line) for line in dataset_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    errors = []
    solution_ids = Counter(str(row.get("solution_id")) for row in rows)
    splits = {"train": [], "validation": [], "test": []}
    if include_shadow:
        splits["shadow"] = []
    streets: Counter[str] = Counter()
    quality: Counter[str] = Counter()
    stack_depths: Counter[str] = Counter()
    action_types: Counter[str] = Counter()

    for index, row in enumerate(rows, start=1):
        if row.get("schema") != DATASET_SCHEMA:
            errors.append(f"row {index}: invalid schema")
        for field in ("spot_id", "solution_id", "config_id", "situation", "recommended_action", "action_evaluations"):
            if not row.get(field):
                errors.append(f"row {index}: missing {field}")
        situation = row.get("situation") or {}
        streets[str(situation.get("street"))] += 1
        quality[str(row.get("quality_status"))] += 1
        metrics = row.get("metrics") or {}
        stack_depths[_bucket(float(metrics.get("effective_stack") or 0.0))] += 1
        for action in row.get("action_evaluations") or []:
            action_types[str(action.get("action_type"))] += 1
        splits[_split_for(str(row.get("spot_id")), include_shadow=include_shadow)].append(row)
    duplicates = sorted(solution_id for solution_id, count in solution_ids.items() if count > 1)
    if duplicates:
        errors.append(f"duplicate solution ids: {len(duplicates)}")

    output_paths = {}
    if split_dir is not None:
        split_dir.mkdir(parents=True, exist_ok=True)
        for split, split_rows in splits.items():
            path = split_dir / f"{split}.jsonl"
            path.write_text(
                "".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in split_rows),
                encoding="utf-8",
            )
            output_paths[split] = str(path)
    return {
        "schema": "pokerbot.solver-training-audit.v1",
        "dataset": str(dataset_path),
        "status": "valid" if not errors else "invalid",
        "row_count": len(rows),
        "errors": errors,
        "duplicate_solution_ids": duplicates,
        "split_counts": {split: len(split_rows) for split, split_rows in splits.items()},
        "split_protocol": "train_75_validation_10_test_10_shadow_5" if include_shadow else "train_80_validation_10_test_10",
        "streets": dict(streets),
        "quality_statuses": dict(quality),
        "stack_depth_buckets": dict(stack_depths),
        "action_types": dict(action_types),
        "split_paths": output_paths,
    }


def _split_for(spot_id: str, *, include_shadow: bool = False) -> str:
    bucket = int(hashlib.sha256(spot_id.encode("utf-8")).hexdigest()[:8], 16) % 100
    if include_shadow:
        if bucket < 75:
            return "train"
        if bucket < 85:
            return "validation"
        if bucket < 95:
            return "test"
        return "shadow"
    if bucket < 80:
        return "train"
    if bucket < 90:
        return "validation"
    return "test"


def _bucket(stack: float) -> str:
    if stack < 20:
        return "<20"
    if stack < 40:
        return "20-39"
    if stack < 75:
        return "40-74"
    if stack < 125:
        return "75-124"
    return "125+"
