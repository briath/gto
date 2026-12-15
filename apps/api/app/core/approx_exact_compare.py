from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any, Dict, Iterable, Optional

from sqlalchemy import case, select
from sqlalchemy.orm import Session

from app.core.approx_mlp_model import predict_approx_mlp_model
from app.core.approx_model_scope import check_approx_btn_vs_bb_flop_scope
from app.core.spot_library import build_spot_id
from app.db.models import SolutionRecord
from app.models.schemas import PokerSituation


COMPARE_SCHEMA = "pokerbot.approx-exact-comparison.v1"
DATASET_REPORT_SCHEMA = "pokerbot.approx-exact-dataset-report.v1"


def find_best_exact_solution(db: Session, situation: PokerSituation) -> Optional[SolutionRecord]:
    quality_order = case(
        (SolutionRecord.quality_status == "validated", 0),
        (SolutionRecord.quality_status == "warning", 1),
        else_=2,
    )
    return db.scalar(
        select(SolutionRecord)
        .where(
            SolutionRecord.spot_id == build_spot_id(situation),
            SolutionRecord.status == "done",
            SolutionRecord.ev_source == "texas_solver_action_evs",
            SolutionRecord.quality_status.in_(("validated", "warning")),
        )
        .order_by(quality_order, SolutionRecord.updated_at.desc())
        .limit(1)
    )


def compare_exact_and_approx(
    model: Dict[str, Any],
    situation: PokerSituation,
    exact_analysis: Dict[str, Any],
    *,
    solution_id: Optional[str] = None,
    quality_status: Optional[str] = None,
) -> Dict[str, Any]:
    scope = check_approx_btn_vs_bb_flop_scope(situation)
    if not scope["eligible"]:
        return {"schema": COMPARE_SCHEMA, "status": "unsupported_scope", **scope}
    exact_action = exact_analysis.get("recommended_action") or {}
    prediction = predict_approx_mlp_model(model, situation.model_dump(mode="json"))
    exact_ev = float(exact_action.get("ev_bb") or 0.0)
    predicted_ev = float(prediction["predicted_best_ev_bb"])
    exact_key = action_key(exact_action)
    predicted_key = str(prediction["predicted_action_key"])
    return {
        "schema": COMPARE_SCHEMA,
        "status": "compared",
        "scope": scope["scope"],
        "warning": "Approximate model output is an offline experiment, not an exact GTO solution.",
        "exact": {
            "source": "texas_solver_action_evs",
            "solution_id": solution_id,
            "quality_status": quality_status,
            "action_key": exact_key,
            "best_ev_bb": round(exact_ev, 6),
        },
        "approximate": prediction,
        "difference": {
            "action_matches": exact_key == predicted_key,
            "best_ev_delta_bb": round(predicted_ev - exact_ev, 6),
            "best_ev_abs_error_bb": round(abs(predicted_ev - exact_ev), 6),
        },
    }


def compare_payload_to_db_exact(db: Session, model: Dict[str, Any], situation: PokerSituation) -> Dict[str, Any]:
    exact = find_best_exact_solution(db, situation)
    if exact is None:
        return {
            "schema": COMPARE_SCHEMA,
            "status": "exact_solution_not_found",
            "spot_id": build_spot_id(situation),
            "warning": "No exact TexasSolver answer is stored for this situation.",
        }
    return compare_exact_and_approx(
        model,
        situation,
        json.loads(exact.analysis_json),
        solution_id=exact.solution_id,
        quality_status=exact.quality_status,
    )


def compare_model_to_dataset(model: Dict[str, Any], dataset_path: Path) -> Dict[str, Any]:
    rows = [json.loads(line) for line in dataset_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    reports = [_compare_dataset_row(model, row) for row in rows]
    compared = [item for item in reports if item["status"] == "compared"]
    matches = sum(bool(item["difference"]["action_matches"]) for item in compared)
    errors = [float(item["difference"]["best_ev_abs_error_bb"]) for item in compared]
    by_stack_bucket: Dict[str, Dict[str, Any]] = {}
    for bucket in sorted({item["stack_bucket"] for item in compared}):
        bucket_items = [item for item in compared if item["stack_bucket"] == bucket]
        bucket_errors = [float(item["difference"]["best_ev_abs_error_bb"]) for item in bucket_items]
        bucket_matches = sum(bool(item["difference"]["action_matches"]) for item in bucket_items)
        by_stack_bucket[bucket] = _metrics(bucket_items, bucket_matches, bucket_errors)
    return {
        "schema": DATASET_REPORT_SCHEMA,
        "dataset": str(dataset_path),
        "row_count": len(rows),
        "compared_count": len(compared),
        "unsupported_scope_count": len(rows) - len(compared),
        "metrics": _metrics(compared, matches, errors),
        "exact_action_distribution": dict(Counter(item["exact"]["action_key"] for item in compared)),
        "predicted_action_distribution": dict(Counter(item["approximate"]["predicted_action_key"] for item in compared)),
        "by_stack_bucket": by_stack_bucket,
    }


def action_key(action: Dict[str, Any]) -> str:
    return f"{action.get('action_type')}:{round(float(action.get('amount') or 0.0), 2)}"


def _compare_dataset_row(model: Dict[str, Any], row: Dict[str, Any]) -> Dict[str, Any]:
    situation = PokerSituation.model_validate(row["situation"])
    report = compare_exact_and_approx(
        model,
        situation,
        {"recommended_action": row.get("recommended_action")},
        solution_id=row.get("solution_id"),
        quality_status=row.get("quality_status"),
    )
    report["spot_id"] = row.get("spot_id")
    report["stack_bucket"] = _stack_bucket(situation)
    return report


def _metrics(items: Iterable[Dict[str, Any]], matches: int, errors: list[float]) -> Dict[str, Any]:
    count = len(list(items)) if not isinstance(items, list) else len(items)
    return {
        "row_count": count,
        "best_action_accuracy": round(matches / count, 6) if count else 0.0,
        "mean_best_ev_abs_error_bb": round(sum(errors) / len(errors), 6) if errors else 0.0,
        "max_best_ev_abs_error_bb": round(max(errors), 6) if errors else 0.0,
    }


def _stack_bucket(situation: PokerSituation) -> str:
    effective_stack_bb = min(player.stack for player in situation.players if player.is_active) / situation.big_blind
    if effective_stack_bb < 20:
        return "under_20bb"
    if effective_stack_bb < 40:
        return "20_39bb"
    if effective_stack_bb < 75:
        return "40_74bb"
    if effective_stack_bb < 125:
        return "75_124bb"
    return "125bb_plus"
