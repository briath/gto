from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, Iterable, List


MODEL_SCHEMA = "pokerbot.approx-knn-model.v1"
RANKS = {rank: index for index, rank in enumerate("23456789TJQKA", start=2)}


def train_approx_knn_model(dataset_path: Path, output_path: Path, *, neighbors: int = 3) -> Dict[str, Any]:
    rows = _read_jsonl(dataset_path)
    exemplars = [
        {
            "spot_id": row["spot_id"],
            "features": situation_features(row["situation"]),
            "recommended_action": row["recommended_action"],
            "action_evaluations": row["action_evaluations"],
        }
        for row in rows
    ]
    artifact = {
        "schema": MODEL_SCHEMA,
        "model_kind": "nearest_neighbor_baseline",
        "neighbors": neighbors,
        "training_rows": len(exemplars),
        "exemplars": exemplars,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(artifact, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return {"schema": MODEL_SCHEMA, "model_kind": artifact["model_kind"], "neighbors": neighbors, "training_rows": len(exemplars), "output": str(output_path)}


def load_approx_knn_model(path: Path) -> Dict[str, Any]:
    artifact = json.loads(path.read_text(encoding="utf-8"))
    if artifact.get("schema") != MODEL_SCHEMA:
        raise ValueError(f"Unsupported approximate model schema: {artifact.get('schema')}")
    return artifact


def predict_approx_actions(model: Dict[str, Any], situation: Dict[str, Any]) -> Dict[str, Any]:
    target = situation_features(situation)
    nearest = sorted(model.get("exemplars", []), key=lambda row: feature_distance(target, row["features"]))[: int(model.get("neighbors") or 1)]
    if not nearest:
        raise ValueError("Approximate model has no exemplars.")
    weighted = []
    votes: Dict[str, float] = {}
    for exemplar in nearest:
        distance = feature_distance(target, exemplar["features"])
        weight = 1.0 / (distance + 1e-6)
        action_key = _action_key(exemplar["recommended_action"])
        weighted.append((distance, weight, action_key, exemplar))
        votes[action_key] = votes.get(action_key, 0.0) + weight
    winner = max(votes, key=votes.get)
    winners = [item for item in weighted if item[2] == winner]
    closest = min(winners, key=lambda item: item[0])[3]
    distance = min(item[0] for item in weighted)
    recommended_action = dict(closest["recommended_action"])
    recommended_action["ev_bb"] = round(
        sum(weight * float(exemplar["recommended_action"].get("ev_bb") or 0.0) for _, weight, _, exemplar in winners)
        / sum(weight for _, weight, _, _ in winners),
        6,
    )
    return {
        "source": "approx_weighted_knn_baseline",
        "confidence": round(max(0.0, 1.0 - distance / 10.0), 4),
        "distance": round(distance, 6),
        "neighbor_count": len(nearest),
        "neighbor_spot_id": closest["spot_id"],
        "recommended_action": recommended_action,
        "action_evaluations": closest["action_evaluations"],
    }


def evaluate_approx_knn_model(model: Dict[str, Any], dataset_path: Path) -> Dict[str, Any]:
    rows = _read_jsonl(dataset_path)
    correct = 0
    distances: List[float] = []
    ev_errors: List[float] = []
    for row in rows:
        prediction = predict_approx_actions(model, row["situation"])
        distances.append(float(prediction["distance"]))
        expected = row["recommended_action"]
        predicted = prediction["recommended_action"]
        if _action_key(expected) == _action_key(predicted):
            correct += 1
        ev_errors.append(abs(float(expected.get("ev_bb") or 0.0) - float(predicted.get("ev_bb") or 0.0)))
    count = len(rows)
    return {
        "schema": "pokerbot.approx-knn-evaluation.v1",
        "model_kind": model["model_kind"],
        "neighbors": int(model.get("neighbors") or 1),
        "row_count": count,
        "best_action_accuracy": round(correct / count, 6) if count else 0.0,
        "mean_neighbor_distance": round(sum(distances) / count, 6) if count else 0.0,
        "mean_best_ev_abs_error_bb": round(sum(ev_errors) / count, 6) if count else 0.0,
    }


def situation_features(situation: Dict[str, Any]) -> List[float]:
    board = situation.get("board_cards") or []
    hero = situation.get("hero_cards") or []
    active_stacks = [float(player.get("stack") or 0.0) for player in situation.get("players", []) if player.get("is_active")]
    stack = min(active_stacks) if active_stacks else 0.0
    board_ranks = sorted((_rank(card) for card in board), reverse=True)
    hero_ranks = sorted((_rank(card) for card in hero), reverse=True)
    board_suits = _suit_counts(board)
    combined = [*board, *hero]
    combined_ranks = [_rank(card) for card in combined]
    combined_suits = _suit_counts(combined)
    unique_board_ranks = sorted(set(board_ranks))
    unique_combined_ranks = sorted(set(combined_ranks))
    top_board_rank = max(board_ranks, default=0)
    middle_board_rank = sorted(board_ranks)[1] if len(board_ranks) >= 3 else 0
    bottom_board_rank = min(board_ranks, default=0)
    return [
        stack / 20.0,
        float(situation.get("pot_size") or 0.0) / 10.0,
        float(situation.get("current_bet") or 0.0) / 10.0,
        *[rank / 14.0 for rank in (board_ranks + [0, 0, 0])[:3]],
        *[rank / 14.0 for rank in (hero_ranks + [0, 0])[:2]],
        float(max(board_suits, default=0)) / 3.0,
        float(len(set(_suit(card) for card in board))) / 3.0 if board else 0.0,
        float(len(set(_suit(card) for card in hero))) / 2.0 if hero else 0.0,
        float(len(set(board_ranks).intersection(hero_ranks))) / 2.0,
        float(len(set(hero_ranks)) == 1),
        float(len(unique_board_ranks) < len(board_ranks)),
        float(sum(rank in board_ranks for rank in hero_ranks)) / 2.0,
        float(top_board_rank in hero_ranks),
        float(middle_board_rank in hero_ranks),
        float(bottom_board_rank in hero_ranks),
        float(sum(rank > top_board_rank for rank in hero_ranks)) / 2.0 if top_board_rank else 0.0,
        float(max(combined_suits, default=0)) / 5.0,
        float(len(unique_combined_ranks)) / 5.0,
        float(_max_window_count(unique_board_ranks, width=4)) / 3.0,
        float(_max_window_count(unique_combined_ranks, width=4)) / 5.0,
    ]


def feature_distance(left: Iterable[float], right: Iterable[float]) -> float:
    return math.sqrt(sum((float(a) - float(b)) ** 2 for a, b in zip(left, right)))


def _read_jsonl(path: Path) -> List[Dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _rank(card: str) -> int:
    return RANKS[str(card)[0].upper()]


def _suit(card: str) -> str:
    return str(card)[1].lower()


def _suit_counts(cards: Iterable[str]) -> List[int]:
    suits: Dict[str, int] = {}
    for card in cards:
        suits[_suit(card)] = suits.get(_suit(card), 0) + 1
    return list(suits.values())


def _max_window_count(ranks: List[int], width: int) -> int:
    return max((sum(1 for candidate in ranks if rank <= candidate <= rank + width) for rank in ranks), default=0)


def _action_key(action: Dict[str, Any]) -> str:
    return f"{action.get('action_type')}:{round(float(action.get('amount') or 0.0), 2)}"
