from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.kb_seed_pack import build_seed_inventory, estimate_seed_situation_count, load_seed_config
from app.db.models import SolutionRecord, SpotDefinition, SpotPackItem


@dataclass(frozen=True)
class MassFillConfigStatus:
    config_path: str
    scope_id: str
    name: str
    generated_count: int
    build_count: int
    planned_count: int
    queued_count: int
    running_count: int
    done_count: int
    failed_count: int
    validated_count: int
    ev_backed_count: int
    real_count: int
    demo_count: int
    usable_count: int
    warning_quality_count: int
    progress_percent: float
    primary_build_id: Optional[str]
    solver_kind: Optional[str]
    coverage: Dict[str, Dict[str, int]]
    warnings: List[str]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "config_path": self.config_path,
            "scope_id": self.scope_id,
            "name": self.name,
            "generated_count": self.generated_count,
            "build_count": self.build_count,
            "planned_count": self.planned_count,
            "queued_count": self.queued_count,
            "running_count": self.running_count,
            "done_count": self.done_count,
            "failed_count": self.failed_count,
            "validated_count": self.validated_count,
            "ev_backed_count": self.ev_backed_count,
            "real_count": self.real_count,
            "demo_count": self.demo_count,
            "usable_count": self.usable_count,
            "warning_quality_count": self.warning_quality_count,
            "progress_percent": self.progress_percent,
            "primary_build_id": self.primary_build_id,
            "solver_kind": self.solver_kind,
            "coverage": self.coverage,
            "warnings": self.warnings,
        }


def assert_mass_fill_database_url(database_url: str) -> None:
    if database_url.startswith("sqlite"):
        raise ValueError(f"Mass fill is blocked on SQLite database: {database_url}. Use Postgres before long fills.")
    if not database_url.startswith("postgresql"):
        raise ValueError(f"Mass fill expects a Postgres database URL, got: {database_url}")


def discover_seed_config_paths(root: Path, explicit_paths: Optional[Iterable[str]] = None) -> List[Path]:
    if explicit_paths:
        return [Path(path) for path in explicit_paths]
    return [path for path in sorted((root / "config" / "kb_seed").glob("*.json")) if _looks_like_seed_config(path)]


def _looks_like_seed_config(path: Path) -> bool:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False
    return isinstance(payload, dict) and all(key in payload for key in ("scope_id", "name", "street", "stack_depths_bb", "pot_bb"))


def build_mass_fill_status(db: Session, config_path: Path) -> MassFillConfigStatus:
    config = load_seed_config(str(config_path))
    generated_count = estimate_seed_situation_count(config)
    inventory = build_seed_inventory(db, config, generated_count=generated_count)
    builds = inventory.metadata.get("builds", []) if inventory.metadata else []
    coverage = _empty_coverage()
    running_count = 0
    validated_count = 0
    warning_quality_count = 0
    warnings: List[str] = []

    for build in builds:
        planned = int(build.get("planned_count") or 0)
        queued = int(build.get("queued_count") or 0)
        done = int(build.get("done_count") or 0)
        failed = int(build.get("failed_count") or 0)
        skipped = int(build.get("skipped_count") or 0)
        running_count += max(0, planned - queued - done - failed - skipped)
        pack_id = build.get("pack_id")
        if pack_id:
            _merge_coverage(coverage, _build_pack_coverage(db, str(pack_id)))
            quality = _build_pack_solution_quality(db, str(pack_id), str(build.get("config_id") or ""))
            validated = quality["validated"]
            warning_quality = quality["warning"]
        else:
            validated = int(build.get("validated_count") or 0)
            warning_quality = int(build.get("quality_status_distribution", {}).get("warning", 0))
        validated_count += validated
        warning_quality_count += warning_quality
        if failed > 0 or int(build.get("failed_solution_count") or 0) > 0:
            warnings.append(f"Build {build.get('build_id')} has failures.")
        solver_kind = str(build.get("solver_kind") or "")
        if solver_kind.startswith("fake"):
            warnings.append(f"Build {build.get('build_id')} uses demo solver kind {solver_kind}.")
        ev_backed = int(build.get("ev_backed_count") or 0)
        real = int(build.get("real_count") or 0)
        if done > validated:
            warnings.append(f"Build {build.get('build_id')} has {done - validated} done solutions without validated quality.")
        if done > ev_backed:
            warnings.append(f"Build {build.get('build_id')} has {done - ev_backed} done solutions without solver EV backing.")
        if done > real:
            warnings.append(f"Build {build.get('build_id')} has {done - real} done solutions not marked as real solver output.")

    planned_count = sum(int(item.get("planned_count") or 0) for item in builds)
    done_count = sum(int(item.get("done_count") or 0) for item in builds)
    failed_count = sum(int(item.get("failed_count") or 0) for item in builds)
    skipped_count = sum(int(item.get("skipped_count") or 0) for item in builds)
    completed = done_count + failed_count + skipped_count
    progress_percent = round((completed / planned_count) * 100.0, 2) if planned_count else 0.0

    return MassFillConfigStatus(
        config_path=str(config_path),
        scope_id=str(config["scope_id"]),
        name=str(config["name"]),
        generated_count=generated_count,
        build_count=len(builds),
        planned_count=planned_count,
        queued_count=sum(int(item.get("queued_count") or 0) for item in builds),
        running_count=running_count,
        done_count=done_count,
        failed_count=failed_count,
        validated_count=validated_count,
        ev_backed_count=sum(int(item.get("ev_backed_count") or 0) for item in builds),
        real_count=sum(int(item.get("real_count") or 0) for item in builds),
        demo_count=sum(int(item.get("demo_count") or 0) for item in builds),
        usable_count=validated_count + warning_quality_count,
        warning_quality_count=warning_quality_count,
        progress_percent=progress_percent,
        primary_build_id=builds[0].get("build_id") if builds else None,
        solver_kind=builds[0].get("solver_kind") if builds else None,
        coverage=coverage,
        warnings=warnings,
    )


def build_mass_fill_report(db: Session, root: Path, config_paths: Optional[Iterable[str]] = None) -> Dict[str, Any]:
    statuses = [build_mass_fill_status(db, path) for path in discover_seed_config_paths(root, config_paths)]
    totals = {
        "configs": len(statuses),
        "generated_count": sum(item.generated_count for item in statuses),
        "planned_count": sum(item.planned_count for item in statuses),
        "queued_count": sum(item.queued_count for item in statuses),
        "running_count": sum(item.running_count for item in statuses),
        "done_count": sum(item.done_count for item in statuses),
        "failed_count": sum(item.failed_count for item in statuses),
        "validated_count": sum(item.validated_count for item in statuses),
        "ev_backed_count": sum(item.ev_backed_count for item in statuses),
        "real_count": sum(item.real_count for item in statuses),
        "demo_count": sum(item.demo_count for item in statuses),
        "usable_count": sum(item.usable_count for item in statuses),
        "warning_quality_count": sum(item.warning_quality_count for item in statuses),
    }
    totals["progress_percent"] = round(((totals["done_count"] + totals["failed_count"]) / totals["planned_count"]) * 100.0, 2) if totals["planned_count"] else 0.0
    report = {"totals": totals, "configs": [item.to_dict() for item in statuses]}
    report["plan"] = build_mass_fill_plan(report)
    return report


def build_mass_fill_plan(report: Dict[str, Any]) -> Dict[str, Any]:
    items = [_planned_config_item(item) for item in report.get("configs", [])]
    next_item = next((item for item in items if item["next_action"] in {"create_build", "continue_solving", "inspect_failures"}), None)
    return {
        "next_config_path": next_item["config_path"] if next_item else None,
        "next_scope_id": next_item["scope_id"] if next_item else None,
        "next_action": next_item["next_action"] if next_item else "done",
        "items": items,
        "all_complete": all(item["fill_status"] == "complete" for item in items) if items else False,
    }


def _planned_config_item(item: Dict[str, Any]) -> Dict[str, Any]:
    generated = int(item.get("generated_count") or 0)
    planned = int(item.get("planned_count") or 0)
    done = int(item.get("done_count") or 0)
    failed = int(item.get("failed_count") or 0)
    running = int(item.get("running_count") or 0)
    queued = int(item.get("queued_count") or 0)

    if failed:
        fill_status = "blocked_failed"
        next_action = "inspect_failures"
    elif planned == 0:
        fill_status = "not_started"
        next_action = "create_build"
    elif done >= max(generated, planned):
        fill_status = "complete"
        next_action = "none"
    elif queued or running or done:
        fill_status = "in_progress"
        next_action = "continue_solving"
    else:
        fill_status = "not_started"
        next_action = "create_build"

    return {
        "config_path": item.get("config_path"),
        "scope_id": item.get("scope_id"),
        "fill_status": fill_status,
        "next_action": next_action,
        "generated_count": generated,
        "planned_count": planned,
        "done_count": done,
        "failed_count": failed,
        "progress_percent": item.get("progress_percent", 0.0),
    }


def _empty_coverage() -> Dict[str, Dict[str, int]]:
    return {"street": {}, "position_family": {}, "stack_depth_bb": {}, "board_texture": {}}


def _build_pack_coverage(db: Session, pack_id: str) -> Dict[str, Dict[str, int]]:
    coverage = _empty_coverage()
    rows = db.execute(
        select(SpotDefinition.street, SpotDefinition.position_family, SpotDefinition.stack_depth_bb, SpotPackItem.tags_json)
        .join(SpotPackItem, SpotPackItem.spot_id == SpotDefinition.spot_id)
        .where(SpotPackItem.pack_id == pack_id)
    ).all()
    for street, position_family, stack_depth_bb, tags_json in rows:
        _increment(coverage["street"], street)
        _increment(coverage["position_family"], position_family)
        stack = str(int(stack_depth_bb) if float(stack_depth_bb).is_integer() else stack_depth_bb)
        _increment(coverage["stack_depth_bb"], stack)
        try:
            tags = json.loads(tags_json or "{}")
        except json.JSONDecodeError:
            tags = {}
        for texture in tags.get("board", []):
            if texture not in {"seed", "flop"} and not str(texture).endswith("_v1"):
                _increment(coverage["board_texture"], str(texture))
    return coverage


def _build_pack_solution_quality(db: Session, pack_id: str, config_id: str) -> Dict[str, int]:
    counts = {"validated": 0, "warning": 0, "failed": 0, "unsupported": 0, "unknown": 0}
    if not config_id:
        return counts
    rows = db.execute(
        select(SolutionRecord.quality_status)
        .join(SpotPackItem, SpotPackItem.spot_id == SolutionRecord.spot_id)
        .where(SpotPackItem.pack_id == pack_id, SolutionRecord.config_id == config_id, SolutionRecord.status == "done")
    ).all()
    for (quality_status,) in rows:
        key = quality_status or "unknown"
        counts[key] = counts.get(key, 0) + 1
    return counts


def _merge_coverage(left: Dict[str, Dict[str, int]], right: Dict[str, Dict[str, int]]) -> None:
    for group, values in right.items():
        for key, count in values.items():
            left.setdefault(group, {})
            left[group][key] = left[group].get(key, 0) + count


def _increment(target: Dict[str, int], key: str) -> None:
    target[key] = target.get(key, 0) + 1
