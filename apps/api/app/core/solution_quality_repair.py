from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.core.solver_quality import attach_quality_metadata
from app.db.repositories import create_or_update_solution_record, get_solution_record, get_spot_definition, list_spot_pack_items
from app.models.schemas import DecisionAnalysis, PokerSituation


def repair_solution_quality_for_pack(
    db: Session,
    pack_id: str,
    config_id: str,
    *,
    apply: bool = False,
    limit: Optional[int] = None,
) -> Dict[str, Any]:
    checked = 0
    repairable = 0
    repaired = 0
    unchanged = 0
    errors: List[str] = []
    items: List[Dict[str, Any]] = []

    for pack_item in list_spot_pack_items(db, pack_id):
        if limit is not None and checked >= limit:
            break
        checked += 1
        solution = get_solution_record(db, _solution_id(pack_item.spot_id, config_id))
        spot = get_spot_definition(db, pack_item.spot_id)
        if solution is None or spot is None or solution.status != "done":
            continue
        try:
            analysis = DecisionAnalysis.model_validate_json(solution.analysis_json)
            situation = PokerSituation.model_validate(json.loads(spot.situation_json))
        except Exception as exc:
            errors.append(f"{pack_item.spot_id}: cannot parse saved solution: {exc}")
            continue

        metadata = dict(analysis.metadata or {})
        if solution.ev_source and not metadata.get("ev_source"):
            metadata["ev_source"] = solution.ev_source
        if solution.run_dir and not metadata.get("run_dir"):
            metadata["run_dir"] = solution.run_dir
        repaired_analysis = attach_quality_metadata(analysis.model_copy(update={"metadata": metadata}), situation)
        repaired_metadata = repaired_analysis.metadata or {}
        next_quality = repaired_metadata.get("quality_status")
        next_ev_source = repaired_metadata.get("ev_source")
        needs_update = solution.quality_status != next_quality or solution.ev_source != next_ev_source

        item = {
            "solution_id": solution.solution_id,
            "spot_id": pack_item.spot_id,
            "before_quality_status": solution.quality_status,
            "after_quality_status": next_quality,
            "before_ev_source": solution.ev_source,
            "after_ev_source": next_ev_source,
            "updated": False,
        }
        if needs_update:
            repairable += 1
            if apply:
                create_or_update_solution_record(db, solution.spot_id, solution.config_id, repaired_analysis, status=solution.status, error=solution.error)
                repaired += 1
                item["updated"] = True
        else:
            unchanged += 1
        items.append(item)

    return {
        "pack_id": pack_id,
        "config_id": config_id,
        "checked_count": checked,
        "repairable_count": repairable,
        "repaired_count": repaired,
        "unchanged_count": unchanged,
        "error_count": len(errors),
        "errors": errors[:20],
        "items": items,
        "apply": apply,
    }


def list_solution_quality_issues_for_pack(
    db: Session,
    pack_id: str,
    config_id: str,
    *,
    limit: Optional[int] = None,
) -> Dict[str, Any]:
    issues: List[Dict[str, Any]] = []
    checked = 0
    for pack_item in list_spot_pack_items(db, pack_id):
        if limit is not None and checked >= limit:
            break
        checked += 1
        solution = get_solution_record(db, _solution_id(pack_item.spot_id, config_id))
        if solution is None or solution.status != "done":
            continue
        reasons: List[str] = []
        if solution.quality_status != "validated":
            reasons.append(f"quality_status={solution.quality_status}")
        if solution.ev_source != "texas_solver_action_evs":
            reasons.append(f"ev_source={solution.ev_source}")
        if reasons:
            quality_checks = []
            try:
                analysis = DecisionAnalysis.model_validate_json(solution.analysis_json)
                quality_checks = (analysis.metadata or {}).get("quality_checks", [])
            except Exception:
                quality_checks = []
            issues.append(
                {
                    "solution_id": solution.solution_id,
                    "spot_id": solution.spot_id,
                    "quality_status": solution.quality_status,
                    "ev_source": solution.ev_source,
                    "reasons": reasons,
                    "quality_checks": quality_checks,
                }
            )
    return {
        "pack_id": pack_id,
        "config_id": config_id,
        "checked_count": checked,
        "issue_count": len(issues),
        "issues": issues,
    }


def _solution_id(spot_id: str, config_id: str) -> str:
    from app.core.spot_library import build_solution_id

    return build_solution_id(spot_id, config_id)
