from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from typing import List, Optional

from app.core.board_texture import classify_board_texture, rank_value
from app.core.state import (
    calculate_amount_to_call,
    calculate_effective_stack,
    calculate_spr,
)
from app.models.schemas import PokerSituation, SolverSettings


@dataclass(frozen=True)
class NormalizedSituation:
    game_type: str
    street: str
    board_cards_sorted: List[str]
    hero_cards_sorted: List[str]
    active_player_count: int
    hero_position: str
    acting_position: str
    button_position: str
    effective_stack_bucket: float
    pot_size_bucket: float
    spr_bucket: float
    current_bet_bucket: float
    amount_to_call_bucket: float
    action_sequence_key: str
    board_texture_key: str
    solver_settings_key: str = "default"


def bucket_to_nearest(value: float, step: float) -> float:
    if step <= 0:
        return round(value, 4)
    return round(round(value / step) * step, 4)


def sort_cards(cards: List[str]) -> List[str]:
    return sorted(cards, key=lambda card: (-rank_value(card), card[1]))


def _position_for_seat(situation: PokerSituation, seat: int) -> str:
    for player in situation.players:
        if player.seat == seat:
            return player.position or f"seat-{seat}"
    return f"seat-{seat}"


def build_action_sequence_key(situation: PokerSituation) -> str:
    parts = []
    for action in situation.action_history:
        amount = bucket_to_nearest(action.amount, 0.25)
        parts.append(
            f"{action.street.value}:{action.player_seat}:{action.action_type.value}:{amount:g}"
        )
    return "|".join(parts) or "no-actions"


def normalize_solver_settings(settings: Optional[SolverSettings]) -> str:
    if settings is None:
        settings = SolverSettings()
    payload = {
        "ip_range": settings.ip_range,
        "oop_range": settings.oop_range,
        "bet_sizes": settings.bet_sizes,
        "raise_sizes": settings.raise_sizes,
        "all_in_enabled": settings.all_in_enabled,
        "allin_threshold": settings.allin_threshold,
        "accuracy": settings.accuracy,
        "max_iteration": settings.max_iteration,
        "threads": settings.threads,
        "dump_rounds": settings.dump_rounds,
    }
    return json.dumps(payload, sort_keys=True, separators=(",", ":"))


def normalize_situation(situation: PokerSituation, settings: Optional[SolverSettings] = None) -> NormalizedSituation:
    big_blind = situation.big_blind or 1.0
    effective_stack_bb = calculate_effective_stack(situation) / big_blind
    pot_bb = situation.pot_size / big_blind
    current_bet_bb = situation.current_bet / big_blind
    amount_to_call_bb = calculate_amount_to_call(situation) / big_blind
    spr = calculate_spr(situation)
    texture = classify_board_texture(situation.board_cards)

    return NormalizedSituation(
        game_type="NLHE",
        street=situation.street.value,
        board_cards_sorted=sort_cards(situation.board_cards),
        hero_cards_sorted=sort_cards(situation.hero_cards),
        active_player_count=len([player for player in situation.players if player.is_active]),
        hero_position=_position_for_seat(situation, situation.hero_seat),
        acting_position=_position_for_seat(situation, situation.player_to_act),
        button_position=_position_for_seat(situation, situation.button_seat),
        effective_stack_bucket=bucket_to_nearest(effective_stack_bb, 1.0),
        pot_size_bucket=bucket_to_nearest(pot_bb, 0.25),
        spr_bucket=bucket_to_nearest(spr if spr is not None else 0.0, 0.5),
        current_bet_bucket=bucket_to_nearest(current_bet_bb, 0.25),
        amount_to_call_bucket=bucket_to_nearest(amount_to_call_bb, 0.25),
        action_sequence_key=build_action_sequence_key(situation),
        board_texture_key=texture.texture_key,
        solver_settings_key=normalize_solver_settings(settings),
    )


def normalized_to_json(normalized: NormalizedSituation) -> str:
    return json.dumps(asdict(normalized), sort_keys=True, separators=(",", ":"))


def build_cache_key(situation: PokerSituation, settings: Optional[SolverSettings] = None) -> str:
    normalized = normalize_situation(situation, settings)
    payload = normalized_to_json(normalized)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
