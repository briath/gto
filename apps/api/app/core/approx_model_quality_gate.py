from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict


def check_approx_model_quality(
    evaluation_path: Path,
    *,
    min_best_action_accuracy: float = 0.85,
    max_mean_best_ev_abs_error_bb: float = 0.35,
) -> Dict[str, Any]:
    evaluation = json.loads(evaluation_path.read_text(encoding="utf-8"))
    accuracy = float(evaluation.get("best_action_accuracy") or 0.0)
    ev_error = float(evaluation.get("mean_best_ev_abs_error_bb") or 0.0)
    checks = {
        "best_action_accuracy": {
            "value": accuracy,
            "threshold": min_best_action_accuracy,
            "passed": accuracy >= min_best_action_accuracy,
        },
        "mean_best_ev_abs_error_bb": {
            "value": ev_error,
            "threshold": max_mean_best_ev_abs_error_bb,
            "passed": ev_error <= max_mean_best_ev_abs_error_bb,
        },
    }
    eligible = all(check["passed"] for check in checks.values())
    return {
        "schema": "pokerbot.approx-model-quality-gate.v1",
        "eligible_for_api_fallback": eligible,
        "checks": checks,
        "recommendation": "eligible_for_guarded_experiment" if eligible else "keep_offline_only_and_improve_model",
    }
