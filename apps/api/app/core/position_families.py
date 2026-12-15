from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional

from app.models.schemas import PokerSituation


@dataclass(frozen=True)
class PositionFamily:
    name: str
    hero_position: str
    villain_position: str
    hero_seat: int
    villain_seat: int
    button_seat: int
    acting_seat: int
    default_pot_bb: float


POSITION_FAMILIES: Dict[str, PositionFamily] = {
    "BTN_vs_BB": PositionFamily("BTN_vs_BB", "BTN", "BB", 0, 1, 0, 0, 6.5),
    "SB_vs_BB": PositionFamily("SB_vs_BB", "SB", "BB", 0, 1, 1, 0, 5.5),
    "CO_vs_BTN": PositionFamily("CO_vs_BTN", "CO", "BTN", 0, 1, 1, 0, 7.0),
    "BB_vs_UTG": PositionFamily("BB_vs_UTG", "BB", "UTG", 0, 1, 1, 0, 8.0),
}


def list_position_families() -> List[PositionFamily]:
    return list(POSITION_FAMILIES.values())


def get_position_family(name: str) -> PositionFamily:
    family = POSITION_FAMILIES.get(name)
    if family is None:
        raise ValueError(f"Unsupported position family: {name}")
    return family


def build_heads_up_flop_spot(
    position_family: str,
    board: List[str],
    hero_cards: List[str],
    stack_bb: float,
    pot_bb: float = None,
) -> PokerSituation:
    return build_heads_up_spot(position_family, "flop", board, hero_cards, stack_bb, pot_bb)


def build_heads_up_spot(
    position_family: str,
    street: str,
    board: List[str],
    hero_cards: List[str],
    stack_bb: float,
    pot_bb: float = None,
    action_history: Optional[List[dict]] = None,
    acting_position: Optional[str] = None,
    current_bet: float = 0.0,
) -> PokerSituation:
    family = get_position_family(position_family)
    expected_board_count = {"flop": 3, "turn": 4, "river": 5}.get(street)
    if expected_board_count is None:
        raise ValueError(f"Unsupported street: {street}")
    if len(board) != expected_board_count:
        raise ValueError(f"Heads-up {street} spot requires exactly {expected_board_count} board cards.")
    if len(hero_cards) != 2:
        raise ValueError("Heads-up spot requires exactly 2 hero cards.")
    stack = round(stack_bb, 4)
    pot = round(pot_bb if pot_bb is not None else family.default_pot_bb, 4)
    position_to_seat = {
        family.hero_position: family.hero_seat,
        family.villain_position: family.villain_seat,
    }
    acting_seat = position_to_seat.get(acting_position, family.acting_seat) if acting_position else family.acting_seat
    normalized_history = _normalize_action_history(action_history, position_to_seat, street, family.villain_seat)
    return PokerSituation(
        hero_cards=hero_cards,
        board_cards=board,
        players=[
            {"seat": family.hero_seat, "stack": stack, "is_active": True, "position": family.hero_position},
            {"seat": family.villain_seat, "stack": stack, "is_active": True, "position": family.villain_position},
        ],
        hero_seat=family.hero_seat,
        acting_seat=acting_seat,
        button_seat=family.button_seat,
        small_blind=0.5,
        big_blind=1.0,
        ante=0.0,
        pot_size=pot,
        current_bet=round(current_bet, 4),
        street=street,
        action_history=normalized_history,
    )


def _normalize_action_history(
    action_history: Optional[List[dict]],
    position_to_seat: Dict[str, int],
    street: str,
    default_villain_seat: int,
) -> List[dict]:
    if not action_history:
        return [{"player_seat": default_villain_seat, "street": street, "action_type": "check", "amount": 0}]
    normalized: list[dict] = []
    for item in action_history:
        player_seat = item.get("player_seat")
        if player_seat is None:
            position = str(item.get("position"))
            if position not in position_to_seat:
                raise ValueError(f"Unknown action position: {position}")
            player_seat = position_to_seat[position]
        normalized.append(
            {
                "player_seat": int(player_seat),
                "street": item["street"],
                "action_type": item["action_type"],
                "amount": float(item.get("amount", 0)),
            }
        )
    return normalized
