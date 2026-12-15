from __future__ import annotations

from typing import Any, Dict, List

from app.models.schemas import ActionType, PokerSituation, Street


def check_approx_btn_vs_bb_flop_scope(situation: PokerSituation) -> Dict[str, Any]:
    blockers: List[str] = []
    active = [player for player in situation.players if player.is_active]
    hero = next((player for player in active if player.seat == situation.hero_seat), None)
    villains = [player for player in active if player.seat != situation.hero_seat]
    villain = villains[0] if len(villains) == 1 else None
    if situation.street != Street.FLOP:
        blockers.append("Approximate model is trained for flop only.")
    if len(active) != 2:
        blockers.append("Approximate model is trained for heads-up spots only.")
    if hero is None or hero.position != "BTN":
        blockers.append("Approximate model requires hero on BTN.")
    if villain is None or villain.position != "BB":
        blockers.append("Approximate model requires the opponent on BB.")
    if situation.acting_seat != situation.hero_seat:
        blockers.append("Approximate model requires action on hero.")
    if len(situation.board_cards) != 3:
        blockers.append("Approximate model requires exactly three flop cards.")
    if abs(float(situation.current_bet)) > 1e-9:
        blockers.append("Approximate model requires a check-to-BTN node without an outstanding bet.")
    if not _matches_training_line(situation):
        blockers.append("Approximate model requires BTN open, BB call, BB flop check training line.")
    tournament = situation.tournament_context or {}
    if any(tournament.get(field) for field in ("payouts", "remaining_players", "stage", "bubble_factor", "icm")):
        blockers.append("Approximate model is chipEV only and cannot use ICM or tournament-stage inputs.")
    return {"eligible": not blockers, "scope": "btn_vs_bb_flop_srp_check_to_btn_chipev", "blockers": blockers}


def _matches_training_line(situation: PokerSituation) -> bool:
    actions = situation.action_history
    if len(actions) != 3:
        return False
    hero_open, villain_call, villain_check = actions
    return (
        hero_open.player_seat == situation.hero_seat
        and hero_open.street == Street.PREFLOP
        and hero_open.action_type == ActionType.BET
        and abs(hero_open.amount - 2.5) <= 1e-6
        and villain_call.player_seat != situation.hero_seat
        and villain_call.street == Street.PREFLOP
        and villain_call.action_type == ActionType.CALL
        and abs(villain_call.amount - 2.5) <= 1e-6
        and villain_check.player_seat != situation.hero_seat
        and villain_check.street == Street.FLOP
        and villain_check.action_type == ActionType.CHECK
    )
