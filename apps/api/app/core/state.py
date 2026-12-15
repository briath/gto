from __future__ import annotations

from typing import List, Optional

from app.models.schemas import (
    ActionType,
    DerivedMetrics,
    LegalAction,
    LegalActionType,
    PokerSituation,
)


BET_SIZE_FRACTIONS = (0.33, 0.50, 0.75, 1.00)


def get_player_stack(situation: PokerSituation, seat: int) -> float:
    for player in situation.players:
        if player.seat == seat:
            return player.stack
    raise ValueError(f"Unknown player seat: {seat}")


def calculate_effective_stack(situation: PokerSituation) -> float:
    hero_stack = get_player_stack(situation, situation.hero_seat)
    opponent_stacks = [
        player.stack
        for player in situation.players
        if player.seat != situation.hero_seat and player.is_active
    ]
    if not opponent_stacks:
        return hero_stack
    return min(hero_stack, max(opponent_stacks))


def calculate_stack_bb(stack: float, big_blind: float) -> float:
    return round(stack / big_blind, 4) if big_blind > 0 else 0


def calculate_spr(situation: PokerSituation) -> Optional[float]:
    if situation.pot_size <= 0:
        return None
    return round(calculate_effective_stack(situation) / situation.pot_size, 4)


def current_street_commitment(situation: PokerSituation, seat: int) -> float:
    committed_action_types = {
        ActionType.CALL,
        ActionType.BET,
        ActionType.RAISE,
        ActionType.ALL_IN,
        ActionType.POST_BLIND,
        ActionType.POST_ANTE,
    }
    return sum(
        item.amount
        for item in situation.action_history
        if item.street == situation.street
        and item.player_seat == seat
        and item.action_type in committed_action_types
    )


def calculate_amount_to_call(situation: PokerSituation) -> float:
    committed = current_street_commitment(situation, situation.player_to_act)
    return round(max(0.0, situation.current_bet - committed), 4)


def calculate_pot_odds(situation: PokerSituation) -> Optional[float]:
    amount_to_call = calculate_amount_to_call(situation)
    if amount_to_call <= 0:
        return None
    denominator = situation.pot_size + amount_to_call
    if denominator <= 0:
        return None
    return round(amount_to_call / denominator, 4)


def calculate_min_raise(situation: PokerSituation) -> float:
    if situation.current_bet <= 0:
        return round(situation.big_blind, 4)
    return round(max(situation.current_bet * 2, situation.current_bet + situation.big_blind), 4)


def get_derived_metrics(situation: PokerSituation) -> DerivedMetrics:
    hero_stack = get_player_stack(situation, situation.hero_seat)
    return DerivedMetrics(
        effective_stack=round(calculate_effective_stack(situation), 4),
        hero_stack_bb=calculate_stack_bb(hero_stack, situation.big_blind),
        pot_bb=calculate_stack_bb(situation.pot_size, situation.big_blind),
        spr=calculate_spr(situation),
        amount_to_call=calculate_amount_to_call(situation),
        pot_odds=calculate_pot_odds(situation),
        min_raise=calculate_min_raise(situation),
    )


def _cap_amount(amount: float, stack: float) -> float:
    return round(min(max(amount, 0.0), stack), 4)


def _label_with_amount(prefix: str, amount: float) -> str:
    return f"{prefix} {amount:g}"


def get_legal_actions(situation: PokerSituation) -> List[LegalAction]:
    actor_stack = get_player_stack(situation, situation.player_to_act)
    amount_to_call = calculate_amount_to_call(situation)

    if actor_stack <= 0:
        return []

    actions: List[LegalAction] = []
    if amount_to_call > 0:
        actions.append(LegalAction(action_type=LegalActionType.FOLD, label="Fold"))
        call_amount = _cap_amount(amount_to_call, actor_stack)
        actions.append(
            LegalAction(
                action_type=LegalActionType.CALL,
                amount=call_amount,
                label=_label_with_amount("Call", call_amount),
            )
        )

        min_raise = calculate_min_raise(situation)
        if actor_stack > call_amount and min_raise < actor_stack:
            actions.append(
                LegalAction(
                    action_type=LegalActionType.RAISE,
                    amount=_cap_amount(min_raise, actor_stack),
                    label=_label_with_amount("Raise", min_raise),
                )
            )

        if actor_stack > call_amount:
            actions.append(
                LegalAction(
                    action_type=LegalActionType.ALL_IN,
                    amount=round(actor_stack, 4),
                    label=_label_with_amount("All-in", actor_stack),
                )
            )
        return actions

    actions.append(LegalAction(action_type=LegalActionType.CHECK, label="Check"))

    for fraction in BET_SIZE_FRACTIONS:
        bet_amount = _cap_amount(situation.pot_size * fraction, actor_stack)
        if bet_amount > 0 and bet_amount < actor_stack:
            percent = int(round(fraction * 100))
            actions.append(
                LegalAction(
                    action_type=LegalActionType.BET,
                    amount=bet_amount,
                    label=f"Bet {percent}% pot",
                )
            )

    actions.append(
        LegalAction(
            action_type=LegalActionType.ALL_IN,
            amount=round(actor_stack, 4),
            label=_label_with_amount("All-in", actor_stack),
        )
    )
    return actions
