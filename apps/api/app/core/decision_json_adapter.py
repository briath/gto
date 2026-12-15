from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from pydantic import ValidationError

from app.models.schemas import ActionHistoryItem, ActionType, Player, PokerSituation, Street


ACTION_ALIASES = {
    "fold": ActionType.FOLD,
    "check": ActionType.CHECK,
    "call": ActionType.CALL,
    "bet": ActionType.BET,
    "raise": ActionType.RAISE,
    "all_in": ActionType.ALL_IN,
    "all-in": ActionType.ALL_IN,
    "allin": ActionType.ALL_IN,
    "post_blind": ActionType.POST_BLIND,
    "blind": ActionType.POST_BLIND,
    "post_ante": ActionType.POST_ANTE,
    "ante": ActionType.POST_ANTE,
}


@dataclass
class DecisionJsonParseResult:
    valid: bool
    situation: Optional[PokerSituation]
    missing_fields: List[str]
    errors: List[str]
    warnings: List[str]
    derived: Dict[str, Any]


def parse_decision_json(payload: Dict[str, Any]) -> DecisionJsonParseResult:
    missing = _missing_required_fields(payload)
    warnings: List[str] = []
    if missing:
        return DecisionJsonParseResult(False, None, missing, [], warnings, {})

    try:
        hero = dict(payload.get("hero") or {})
        pot = dict(payload.get("pot") or {})
        blinds = dict(payload.get("blinds") or {})
        dealer = dict(payload.get("dealer") or {})
        game = dict(payload.get("game") or {})

        hero_seat = int(hero["seat"])
        big_blind = float(blinds["bb"])
        small_blind = float(blinds["sb"])
        current_bet = _current_bet(payload)
        players = _players(payload, hero_seat)
        action_history = _action_history(payload.get("action_history") or [])
        situation = PokerSituation(
            hero_cards=list(hero["cards"]),
            board_cards=list(payload.get("board") or []),
            players=players,
            hero_seat=hero_seat,
            acting_seat=_acting_seat(payload, hero_seat),
            button_seat=int(dealer["button_seat"]),
            small_blind=small_blind,
            big_blind=big_blind,
            ante=float(blinds.get("ante") or 0),
            pot_size=float(pot["total"]),
            current_bet=current_bet,
            street=Street(str(game["street"]).lower()),
            action_history=action_history,
            tournament_context=_tournament_context(payload, players, hero_seat, big_blind),
        )
        return DecisionJsonParseResult(True, situation, [], [], warnings, _derived_payload(players, hero_seat, big_blind, current_bet))
    except (KeyError, TypeError, ValueError, ValidationError) as exc:
        return DecisionJsonParseResult(False, None, missing, [str(exc)], warnings, {})


def _missing_required_fields(payload: Dict[str, Any]) -> List[str]:
    paths = [
        "game.street",
        "hero.seat",
        "hero.cards",
        "hero.stack",
        "players",
        "board",
        "pot.total",
        "blinds.sb",
        "blinds.bb",
        "dealer.button_seat",
    ]
    missing = [path for path in paths if _get_path(payload, path) in (None, "")]
    if isinstance(payload.get("players"), list) and not payload.get("players"):
        missing.append("players")
    return list(dict.fromkeys(missing))


def _get_path(payload: Dict[str, Any], path: str) -> Any:
    current: Any = payload
    for part in path.split("."):
        if not isinstance(current, dict) or part not in current:
            return None
        current = current[part]
    return current


def _players(payload: Dict[str, Any], hero_seat: int) -> List[Player]:
    hero = dict(payload.get("hero") or {})
    raw_players = list(payload.get("players") or [])
    players_by_seat = {
        hero_seat: Player(
            seat=hero_seat,
            stack=float(hero["stack"]),
            is_active=True,
            name=hero.get("name") or "Hero",
            position=hero.get("position"),
        )
    }
    for item in raw_players:
        row = dict(item or {})
        seat = int(row["seat"])
        players_by_seat[seat] = Player(
            seat=seat,
            stack=float(row.get("stack") if row.get("stack") is not None else row.get("chips", 0)),
            is_active=str(row.get("status") or "active").lower() not in {"folded", "out", "sitting_out"},
            name=row.get("name"),
            position=row.get("position"),
        )
    if len(players_by_seat) < 2:
        raise ValueError("At least hero and one opponent are required")
    return list(sorted(players_by_seat.values(), key=lambda player: player.seat))


def _action_history(raw_actions: List[Dict[str, Any]]) -> List[ActionHistoryItem]:
    actions = []
    current_wager_by_street: Dict[Street, float] = {}
    for item in raw_actions:
        row = dict(item or {})
        action_value = str(row.get("action") or row.get("action_type") or "").lower()
        if action_value not in ACTION_ALIASES:
            raise ValueError(f"Unsupported action: {action_value}")
        street = Street(str(row["street"]).lower())
        action_type = ACTION_ALIASES[action_value]
        amount = float(row.get("amount") or 0)
        if action_type == ActionType.RAISE and current_wager_by_street.get(street, 0.0) <= 0:
            action_type = ActionType.BET
        actions.append(
            ActionHistoryItem(
                player_seat=int(row.get("seat") if row.get("seat") is not None else row.get("player_seat")),
                street=street,
                action_type=action_type,
                amount=amount,
                pot_after_action=float(row["pot_after_action"]) if row.get("pot_after_action") is not None else None,
            )
        )
        if action_type in {ActionType.BET, ActionType.RAISE, ActionType.ALL_IN, ActionType.POST_BLIND}:
            current_wager_by_street[street] = max(current_wager_by_street.get(street, 0.0), amount)
    return actions


def _current_bet(payload: Dict[str, Any]) -> float:
    pot = dict(payload.get("pot") or {})
    if pot.get("current_bet") is not None:
        return float(pot.get("current_bet") or 0)
    player_bets = [float((player or {}).get("current_bet") or 0) for player in payload.get("players") or []]
    return max(player_bets, default=0.0)


def _acting_seat(payload: Dict[str, Any], hero_seat: int) -> int:
    if payload.get("acting_seat") is not None:
        return int(payload["acting_seat"])
    action_to = payload.get("action_to") or {}
    if isinstance(action_to, dict) and action_to.get("seat") is not None:
        return int(action_to["seat"])
    return hero_seat


def _tournament_context(payload: Dict[str, Any], players: List[Player], hero_seat: int, big_blind: float) -> Dict[str, Any]:
    context = dict(payload.get("tournament") or {})
    context["format"] = (payload.get("game") or {}).get("format")
    context["table_stack_pressure"] = _stack_pressure(players, hero_seat, big_blind)
    return context


def _stack_pressure(players: List[Player], hero_seat: int, big_blind: float) -> Dict[str, Any]:
    hero_stack = next(player.stack for player in players if player.seat == hero_seat)
    opponents = [player for player in players if player.seat != hero_seat and player.is_active]
    covered = [player.seat for player in opponents if hero_stack > player.stack]
    covering = [player.seat for player in opponents if player.stack > hero_stack]
    effective = min([hero_stack] + [player.stack for player in opponents]) if opponents else hero_stack
    return {
        "hero_stack_bb": round(hero_stack / big_blind, 4) if big_blind > 0 else 0,
        "effective_stack_bb": round(effective / big_blind, 4) if big_blind > 0 else 0,
        "hero_covers_seats": covered,
        "seats_covering_hero": covering,
        "active_opponent_stacks": {str(player.seat): player.stack for player in opponents},
    }


def _derived_payload(players: List[Player], hero_seat: int, big_blind: float, current_bet: float) -> Dict[str, Any]:
    return {
        "current_bet": current_bet,
        "stack_pressure": _stack_pressure(players, hero_seat, big_blind),
    }
