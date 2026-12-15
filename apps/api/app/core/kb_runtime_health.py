from __future__ import annotations

from typing import Any, Dict, Iterable, Optional

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.core.mass_fill_control import build_mass_fill_report
from app.db.models import KnowledgeBaseBuild, SolutionRecord, SpotDefinition


def build_kb_runtime_health(
    db: Session,
    root,
    *,
    database_url: str,
    config_paths: Optional[Iterable[str]] = None,
) -> Dict[str, Any]:
    db.execute(text("SELECT 1"))
    fill = build_mass_fill_report(db, root, config_paths)
    solution_counts = _solution_counts(db)
    return {
        "status": "healthy",
        "database": {
            "backend": database_url.split(":", 1)[0],
            "persistent_postgres": database_url.startswith("postgresql"),
            "reachable": True,
        },
        "counts": {
            "spots": _count(db, SpotDefinition),
            "builds": _count(db, KnowledgeBaseBuild),
            "solutions": _count(db, SolutionRecord),
            **solution_counts,
        },
        "fill": fill,
        "warnings": _warnings(database_url, fill, solution_counts),
    }


def _count(db: Session, model) -> int:
    return int(db.scalar(select(func.count()).select_from(model)) or 0)


def _solution_counts(db: Session) -> Dict[str, int]:
    rows = db.execute(
        select(SolutionRecord.quality_status, SolutionRecord.ev_source, SolutionRecord.status, func.count())
        .group_by(SolutionRecord.quality_status, SolutionRecord.ev_source, SolutionRecord.status)
    ).all()
    result = {
        "done_solutions": 0,
        "validated_solutions": 0,
        "warning_solutions": 0,
        "real_ev_solutions": 0,
    }
    for quality, ev_source, status, count in rows:
        count = int(count)
        if status == "done":
            result["done_solutions"] += count
            if quality == "validated":
                result["validated_solutions"] += count
            if quality == "warning":
                result["warning_solutions"] += count
            if ev_source == "texas_solver_action_evs":
                result["real_ev_solutions"] += count
    return result


def _warnings(database_url: str, fill: Dict[str, Any], solution_counts: Dict[str, int]) -> list[str]:
    warnings: list[str] = []
    if not database_url.startswith("postgresql"):
        warnings.append("Runtime database is not Postgres; do not run long fills.")
    if fill["totals"]["failed_count"]:
        warnings.append("At least one mass-fill item failed.")
    if solution_counts["warning_solutions"]:
        warnings.append(f"{solution_counts['warning_solutions']} solutions have reviewable quality warnings.")
    return warnings
