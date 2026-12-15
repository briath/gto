import json

from app.core.training_dataset_audit import audit_solver_training_dataset
from app.core.training_dataset_export import DATASET_SCHEMA


def _row(spot_id: str, solution_id: str):
    return {
        "schema": DATASET_SCHEMA,
        "spot_id": spot_id,
        "solution_id": solution_id,
        "config_id": "config",
        "quality_status": "validated",
        "situation": {"street": "flop"},
        "recommended_action": {"action_type": "check"},
        "action_evaluations": [{"action_type": "check"}],
        "metrics": {"effective_stack": 30},
    }


def test_training_dataset_audit_writes_deterministic_splits(tmp_path):
    dataset = tmp_path / "dataset.jsonl"
    dataset.write_text("\n".join(json.dumps(_row(f"spot-{index}", f"solution-{index}")) for index in range(20)), encoding="utf-8")

    report = audit_solver_training_dataset(dataset, tmp_path / "splits")

    assert report["status"] == "valid"
    assert sum(report["split_counts"].values()) == 20
    assert report["stack_depth_buckets"] == {"20-39": 20}
    assert (tmp_path / "splits" / "train.jsonl").exists()


def test_training_dataset_audit_rejects_duplicate_solution_ids(tmp_path):
    dataset = tmp_path / "dataset.jsonl"
    dataset.write_text("\n".join(json.dumps(_row(f"spot-{index}", "same")) for index in range(2)), encoding="utf-8")

    report = audit_solver_training_dataset(dataset)

    assert report["status"] == "invalid"
    assert report["duplicate_solution_ids"] == ["same"]


def test_training_dataset_audit_can_reserve_shadow_split(tmp_path):
    dataset = tmp_path / "dataset.jsonl"
    dataset.write_text("\n".join(json.dumps(_row(f"spot-{index}", f"solution-{index}")) for index in range(200)), encoding="utf-8")

    report = audit_solver_training_dataset(dataset, tmp_path / "splits", include_shadow=True)

    assert report["split_protocol"] == "train_75_validation_10_test_10_shadow_5"
    assert sum(report["split_counts"].values()) == 200
    assert report["split_counts"]["shadow"] > 0
    assert (tmp_path / "splits" / "shadow.jsonl").exists()
