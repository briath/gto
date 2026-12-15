from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.core.decision_json_smoke import build_decision_json_payload_from_situation
from app.core.spot_library import build_solution_id
from app.db.repositories import get_solution_record, get_solver_config_version, get_spot_definition, list_spot_pack_items
from app.models.schemas import PokerSituation, SolverSettings


def export_ready_decision_json_samples(
    db: Session,
    *,
    pack_id: str,
    config_id: str,
    target_dir: Path,
    limit: int = 5,
    overwrite: bool = False,
) -> Dict[str, Any]:
    solver_config = get_solver_config_version(db, config_id)
    if solver_config is None:
        raise ValueError(f"Solver config not found: {config_id}")
    settings = SolverSettings.model_validate_json(solver_config.settings_json)
    target_dir.mkdir(parents=True, exist_ok=True)
    files: List[str] = []
    skipped = 0

    for item in list_spot_pack_items(db, pack_id):
        if len(files) >= limit:
            break
        solution = get_solution_record(db, build_solution_id(item.spot_id, config_id))
        if solution is None or solution.status != "done":
            continue
        if solution.ev_source != "texas_solver_action_evs" or solution.quality_status not in {"validated", "warning"}:
            continue
        spot = get_spot_definition(db, item.spot_id)
        if spot is None:
            continue
        situation = PokerSituation.model_validate_json(spot.situation_json)
        payload = build_decision_json_payload_from_situation(
            situation,
            settings,
            solver_kind=solver_config.solver_kind,
            solver_version=solver_config.solver_version,
            config_name="kb-export",
        )
        path = target_dir / f"{item.spot_id}.json"
        if path.exists() and not overwrite:
            skipped += 1
            continue
        path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        files.append(str(path))

    return {
        "pack_id": pack_id,
        "config_id": config_id,
        "exported_count": len(files),
        "skipped_count": skipped,
        "files": files,
    }
