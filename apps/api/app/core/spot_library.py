from __future__ import annotations

import hashlib
import json
from typing import Any, Dict

from app.core.normalization import build_action_sequence_key, bucket_to_nearest
from app.core.state import calculate_effective_stack
from app.models.schemas import DecisionAnalysis, PokerSituation, SolverSettings


DEMO_SOLVER_KINDS = {"fake", "fake_external_solver", "mock", "mock_solver"}
REAL_SOLVER_KINDS = {"texas_solver", "postflop_solver"}


def is_demo_solver_kind(solver_kind: str | None) -> bool:
    return (solver_kind or "").lower() in DEMO_SOLVER_KINDS


def is_real_solver_kind(solver_kind: str | None) -> bool:
    normalized = (solver_kind or "").lower()
    return normalized in REAL_SOLVER_KINDS or (normalized and normalized not in DEMO_SOLVER_KINDS)


def build_spot_payload(situation: PokerSituation) -> Dict[str, Any]:
    active_positions = [
        (player.position or f"seat-{player.seat}")
        for player in sorted(situation.players, key=lambda item: item.seat)
        if player.is_active
    ]
    position_family = "_vs_".join(active_positions) if active_positions else "unknown"
    stack_depth_bb = bucket_to_nearest(calculate_effective_stack(situation) / situation.big_blind, 1.0)
    return {
        "game": "NLHE",
        "format": "tournament",
        "street": situation.street.value,
        "position_family": position_family.lower(),
        "stack_depth_bb": stack_depth_bb,
        "pot_type": infer_pot_type(situation),
        "board_cards": situation.board_cards,
        "hero_cards": situation.hero_cards,
        "action_line": build_action_sequence_key(situation),
    }


def build_spot_id(situation: PokerSituation) -> str:
    payload = build_spot_payload(situation)
    board = "".join(card.lower() for card in payload["board_cards"]) or "preflop"
    hero = "".join(card.lower() for card in payload["hero_cards"]) or "range"
    action_hash = _short_hash(payload["action_line"])
    return (
        f"{payload['position_family']}_{payload['street']}_{board}_{hero}_"
        f"{int(payload['stack_depth_bb'])}bb_{payload['pot_type']}_{action_hash}"
    )


def build_solver_config_payload(
    settings: SolverSettings,
    solver_kind: str = "texas_solver",
    solver_version: str | None = None,
) -> Dict[str, Any]:
    return {
        "solver_kind": solver_kind,
        "solver_version": solver_version,
        "settings": settings.model_dump(mode="json"),
    }


def build_solver_config_hash(
    settings: SolverSettings,
    solver_kind: str = "texas_solver",
    solver_version: str | None = None,
) -> str:
    payload = json.dumps(
        build_solver_config_payload(settings, solver_kind, solver_version),
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def build_config_id(
    settings: SolverSettings,
    solver_kind: str = "texas_solver",
    solver_version: str | None = None,
) -> str:
    return f"{solver_kind}_{build_solver_config_hash(settings, solver_kind, solver_version)[:16]}"


def build_solution_id(spot_id: str, config_id: str) -> str:
    return f"{spot_id}__{config_id}"


def solution_metadata(analysis: DecisionAnalysis) -> Dict[str, Any]:
    metadata = analysis.metadata or {}
    return {
        "quality_status": metadata.get("quality_status"),
        "node_path": metadata.get("node_path"),
        "ev_source": metadata.get("ev_source"),
        "run_dir": metadata.get("run_dir"),
    }


def infer_pot_type(situation: PokerSituation) -> str:
    raises = [item for item in situation.action_history if item.action_type.value == "raise"]
    bets = [item for item in situation.action_history if item.action_type.value == "bet"]
    if raises:
        return "raised"
    if bets:
        return "bet"
    return "srp"


def _short_hash(value: str) -> str:
    return hashlib.sha1(value.encode("utf-8")).hexdigest()[:8]
