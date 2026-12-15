import json

from app.core.approx_model_quality_gate import check_approx_model_quality


def test_approx_model_quality_gate_accepts_good_holdout(tmp_path):
    path = tmp_path / "evaluation.json"
    path.write_text(json.dumps({"best_action_accuracy": 0.9, "mean_best_ev_abs_error_bb": 0.2}), encoding="utf-8")

    report = check_approx_model_quality(path)

    assert report["eligible_for_api_fallback"] is True


def test_approx_model_quality_gate_blocks_weak_holdout(tmp_path):
    path = tmp_path / "evaluation.json"
    path.write_text(json.dumps({"best_action_accuracy": 0.7, "mean_best_ev_abs_error_bb": 0.6}), encoding="utf-8")

    report = check_approx_model_quality(path)

    assert report["eligible_for_api_fallback"] is False
    assert report["recommendation"] == "keep_offline_only_and_improve_model"
