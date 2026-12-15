import json

from app.core.approx_mlp_model import evaluate_approx_mlp_model, load_approx_mlp_model, train_approx_mlp_model
from app.core.training_dataset_export import DATASET_SCHEMA


def _row(index: int):
    stack = 20.0 if index < 10 else 100.0
    action = "check" if stack < 50 else "bet"
    evaluation = {"action_type": action, "amount": 0.0, "ev_bb": stack / 100.0}
    return {
        "schema": DATASET_SCHEMA,
        "spot_id": f"spot-{index}",
        "solution_id": f"solution-{index}",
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
    }


def test_mlp_experiment_trains_and_evaluates(tmp_path):
    dataset = tmp_path / "dataset.jsonl"
    model_path = tmp_path / "model.joblib"
    dataset.write_text("\n".join(json.dumps(_row(index)) for index in range(20)), encoding="utf-8")

    train_approx_mlp_model(dataset, model_path, hidden_layers=(4,), max_iter=120)
    report = evaluate_approx_mlp_model(load_approx_mlp_model(model_path), dataset)

    assert report["row_count"] == 20
    assert report["best_action_accuracy"] >= 0.5
