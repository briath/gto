from __future__ import annotations

from typing import Any, Dict, Optional

from app.models.schemas import PokerSituation, SolverSettings


def build_decision_json_payload_from_situation(
    situation: PokerSituation,
    settings: SolverSettings,
    *,
    solver_kind: str,
    solver_version: Optional[str] = None,
    config_name: str = "kb-smoke",
    allow_similar: bool = False,
    allow_mock_fallback: bool = False,
    auto_queue: bool = False,
) -> Dict[str, Any]:
    hero = next(player for player in situation.players if player.seat == situation.hero_seat)
    opponents = [player for player in situation.players if player.seat != situation.hero_seat]
    return {
        "game": {
            "type": "nlhe",
            "format": (situation.tournament_context or {}).get("format", "tournament"),
            "table_size": len(situation.players),
            "street": situation.street.value,
        },
        "hero": {
            "seat": hero.seat,
            "position": hero.position,
            "cards": list(situation.hero_cards),
            "stack": hero.stack,
        },
        "players": [
            {
                "seat": player.seat,
                "position": player.position,
                "stack": player.stack,
                "current_bet": 0,
                "status": "active" if player.is_active else "folded",
            }
            for player in opponents
        ],
        "board": list(situation.board_cards),
        "pot": {
            "total": situation.pot_size,
            "to_call": max(0.0, situation.current_bet),
            "current_bet": situation.current_bet,
        },
        "blinds": {
            "sb": situation.small_blind,
            "bb": situation.big_blind,
            "ante": situation.ante,
        },
        "dealer": {"button_seat": situation.button_seat},
        "acting_seat": situation.acting_seat,
        "action_history": [
            {
                "street": action.street.value,
                "seat": action.player_seat,
                "action": action.action_type.value,
                "amount": action.amount,
                "pot_after_action": action.pot_after_action,
            }
            for action in situation.action_history
        ],
        "tournament": situation.tournament_context or {},
        "settings": settings.model_dump(mode="json"),
        "solver_kind": solver_kind,
        "solver_version": solver_version,
        "config_name": config_name,
        "allow_mock_fallback": allow_mock_fallback,
        "allow_similar": allow_similar,
        "auto_queue": auto_queue,
    }
