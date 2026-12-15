import json

from app.core.approx_knn_model import evaluate_approx_knn_model, load_approx_knn_model, predict_approx_actions, train_approx_knn_model
from app.core.training_dataset_export import DATASET_SCHEMA


def _row(spot_id: str, stack: float, action: str):
    evaluation = {"action_type": action, "amount": 0.0, "ev_bb": stack / 100.0}
    return {
        "schema": DATASET_SCHEMA,
        "spot_id": spot_id,
        "solution_id": f"{spot_id}-solution",
        "config_id": "config",
        "quality_status": "validated",
        "ev_source": "texas_solver_action_evs",
        "situation": {
            "hero_cards": ["As", "Kd"],
            "board_cards": ["Qh", "7s", "3d"],
            "players": [{"stack": stack, "is_active": True}, {"stack": stack, "is_active": True}],
            "pot_size": 5.5,
            "current_bet": 0.0,
        },
        "recommended_action": evaluation,
        "action_evaluations": [evaluation],
        "metrics": {"effective_stack": stack},
    }


def test_approx_knn_model_trains_predicts_and_evaluates(tmp_path):
    train = tmp_path / "train.jsonl"
    test = tmp_path / "test.jsonl"
    model_path = tmp_path / "model.json"
    train.write_text("\n".join(json.dumps(row) for row in [_row("short", 20, "check"), _row("deep", 100, "bet")]), encoding="utf-8")
    test.write_text(json.dumps(_row("near-short", 22, "check")), encoding="utf-8")

    train_approx_knn_model(train, model_path)
    model = load_approx_knn_model(model_path)
    prediction = predict_approx_actions(model, _row("query", 21, "check")["situation"])
    report = evaluate_approx_knn_model(model, test)

    assert prediction["neighbor_spot_id"] == "short"
    assert report["best_action_accuracy"] == 1.0
