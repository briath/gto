import json
from pathlib import Path

from app.core.approx_exact_compare import compare_exact_and_approx, compare_model_to_dataset
from app.core.kb_seed_pack import generate_seed_situations, load_seed_config


ROOT = Path(__file__).resolve().parents[3]
CONFIG = ROOT / "config" / "kb_seed" / "btn_vs_bb_flop_seed.json"


class _Classifier:
    classes_ = ["bet:2.0", "check:0.0"]

    def predict(self, features):
        return ["check:0.0"] * len(features)

    def predict_proba(self, features):
        return [[0.1, 0.9] for _ in features]


class _Regressor:
    def predict(self, features):
        return [0.25] * len(features)


def _model():
    return {"classifier": _Classifier(), "regressor": _Regressor()}


def _situation():
    return generate_seed_situations(load_seed_config(str(CONFIG)), limit=1)[0].situation


def test_comparator_reports_action_match_and_ev_error():
    report = compare_exact_and_approx(
        _model(),
        _situation(),
        {"recommended_action": {"action_type": "check", "amount": 0.0, "ev_bb": 0.1}},
        solution_id="solution-1",
        quality_status="validated",
    )

    assert report["status"] == "compared"
    assert report["difference"]["action_matches"] is True
    assert report["difference"]["best_ev_abs_error_bb"] == 0.15
    assert report["exact"]["source"] == "texas_solver_action_evs"


def test_dataset_comparator_groups_stack_buckets(tmp_path):
    situation = _situation()
    path = tmp_path / "test.jsonl"
    row = {
        "spot_id": "spot-1",
        "solution_id": "solution-1",
        "quality_status": "validated",
        "situation": situation.model_dump(mode="json"),
        "recommended_action": {"action_type": "check", "amount": 0.0, "ev_bb": 0.1},
    }
    path.write_text(json.dumps(row) + "\n", encoding="utf-8")

    report = compare_model_to_dataset(_model(), path)

    assert report["compared_count"] == 1
    assert report["metrics"]["best_action_accuracy"] == 1.0
    assert report["by_stack_bucket"]["20_39bb"]["mean_best_ev_abs_error_bb"] == 0.15
