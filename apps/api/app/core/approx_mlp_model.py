from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

import joblib
from sklearn.neural_network import MLPClassifier, MLPRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from app.core.approx_knn_model import situation_features


MODEL_SCHEMA = "pokerbot.approx-mlp-model.v1"


def train_approx_mlp_model(
    dataset_path: Path,
    output_path: Path,
    *,
    hidden_layers: tuple[int, ...] = (32, 16),
    max_iter: int = 400,
    random_state: int = 42,
) -> Dict[str, Any]:
    rows = _read_jsonl(dataset_path)
    features = [situation_features(row["situation"]) for row in rows]
    labels = [_action_key(row["recommended_action"]) for row in rows]
    ev_targets = [float(row["recommended_action"].get("ev_bb") or 0.0) for row in rows]
    classifier = make_pipeline(
        StandardScaler(),
        MLPClassifier(hidden_layer_sizes=hidden_layers, max_iter=max_iter, random_state=random_state),
    )
    regressor = make_pipeline(
        StandardScaler(),
        MLPRegressor(hidden_layer_sizes=hidden_layers, max_iter=max_iter, random_state=random_state),
    )
    classifier.fit(features, labels)
    regressor.fit(features, ev_targets)
    artifact = {
        "schema": MODEL_SCHEMA,
        "model_kind": "sklearn_mlp_baseline",
        "training_rows": len(rows),
        "hidden_layers": hidden_layers,
        "max_iter": max_iter,
        "random_state": random_state,
        "classifier": classifier,
        "regressor": regressor,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(artifact, output_path)
    return _artifact_summary(artifact, output_path)


def load_approx_mlp_model(path: Path) -> Dict[str, Any]:
    artifact = joblib.load(path)
    if artifact.get("schema") != MODEL_SCHEMA:
        raise ValueError(f"Unsupported approximate MLP schema: {artifact.get('schema')}")
    return artifact


def evaluate_approx_mlp_model(model: Dict[str, Any], dataset_path: Path) -> Dict[str, Any]:
    rows = _read_jsonl(dataset_path)
    features = [situation_features(row["situation"]) for row in rows]
    expected_labels = [_action_key(row["recommended_action"]) for row in rows]
    expected_evs = [float(row["recommended_action"].get("ev_bb") or 0.0) for row in rows]
    predicted_labels = list(model["classifier"].predict(features)) if rows else []
    predicted_evs = list(model["regressor"].predict(features)) if rows else []
    correct = sum(left == right for left, right in zip(expected_labels, predicted_labels))
    errors = [abs(expected - predicted) for expected, predicted in zip(expected_evs, predicted_evs)]
    return {
        "schema": "pokerbot.approx-mlp-evaluation.v1",
        "model_kind": model["model_kind"],
        "row_count": len(rows),
        "best_action_accuracy": round(correct / len(rows), 6) if rows else 0.0,
        "mean_best_ev_abs_error_bb": round(sum(errors) / len(errors), 6) if errors else 0.0,
    }


def predict_approx_mlp_model(model: Dict[str, Any], situation: Dict[str, Any]) -> Dict[str, Any]:
    features = [situation_features(situation)]
    label = str(model["classifier"].predict(features)[0])
    probabilities = model["classifier"].predict_proba(features)[0]
    classes = model["classifier"].classes_
    confidence = max(float(value) for value in probabilities)
    return {
        "source": "approx_mlp_offline_experiment",
        "predicted_action_key": label,
        "predicted_best_ev_bb": round(float(model["regressor"].predict(features)[0]), 6),
        "confidence": round(confidence, 6),
        "class_probabilities": {str(key): round(float(value), 6) for key, value in zip(classes, probabilities)},
    }


def _artifact_summary(artifact: Dict[str, Any], output_path: Path) -> Dict[str, Any]:
    return {
        "schema": artifact["schema"],
        "model_kind": artifact["model_kind"],
        "training_rows": artifact["training_rows"],
        "hidden_layers": list(artifact["hidden_layers"]),
        "max_iter": artifact.get("max_iter"),
        "classifier_iterations": artifact["classifier"].named_steps["mlpclassifier"].n_iter_,
        "regressor_iterations": artifact["regressor"].named_steps["mlpregressor"].n_iter_,
        "converged": _converged(artifact),
        "random_state": artifact["random_state"],
        "output": str(output_path),
    }


def _converged(artifact: Dict[str, Any]) -> bool:
    max_iter = int(artifact.get("max_iter") or 0)
    if not max_iter:
        return False
    classifier_iterations = artifact["classifier"].named_steps["mlpclassifier"].n_iter_
    regressor_iterations = artifact["regressor"].named_steps["mlpregressor"].n_iter_
    return classifier_iterations < max_iter and regressor_iterations < max_iter


def _read_jsonl(path: Path) -> List[Dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _action_key(action: Dict[str, Any]) -> str:
    return f"{action.get('action_type')}:{round(float(action.get('amount') or 0.0), 2)}"
