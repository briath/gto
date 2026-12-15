from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from app.core.state import calculate_amount_to_call
from app.models.schemas import ActionEvaluation, ActionType, LegalActionType, PokerSituation, Verdict


EV_KEYS = {
    "ev",
    "evs",
    "cfv",
    "value",
    "values",
    "payoff",
    "player_payoff",
    "action_ev",
    "action_evs",
    "action_evs_bb",
    "action_values",
    "children_utilities",
}
ACTION_EV_KEYS = ("action_evs_bb", "action_evs", "action_ev", "action_values", "children_utilities", "evs")


@dataclass(frozen=True)
class TexasSolverNode:
    node_type: str
    actions: List[str]
    player: Optional[int]
    children: Dict[str, Any]
    dealcards: Dict[str, Any]
    strategy_actions: List[str]
    combo_strategy: Dict[str, List[float]]
    raw_node: Dict[str, Any] = field(repr=False)


@dataclass(frozen=True)
class TexasSolverDecision:
    evaluations: List[ActionEvaluation]
    metadata: Dict[str, Any]
    explanation: str


def parse_texas_solver_decision(payload: Any, situation: PokerSituation) -> TexasSolverDecision:
    if not isinstance(payload, dict):
        return _fixture_decision(payload, situation)
    actions = payload.get("actions")
    if not isinstance(actions, list):
        raise ValueError("TexasSolver output must contain actions list")
    if actions and not isinstance(actions[0], str):
        return _fixture_decision(payload, situation)

    root = parse_node(payload)
    resolved_node, path, resolution = find_decision_node(root, situation)
    if resolution != "resolved":
        raise ValueError(f"TexasSolver action-node traversal did not resolve: {resolution}")
    if resolved_node.node_type == "chance_node":
        raise ValueError(f"TexasSolver chance node traversal did not resolve: {resolution}")
    if not resolved_node.actions:
        raise ValueError("Resolved TexasSolver node does not contain actions")

    hero_combo = find_hero_combo(resolved_node.combo_strategy, situation.hero_cards)
    frequencies = resolved_node.combo_strategy.get(hero_combo) if hero_combo else None
    frequency_fallback = False
    if not isinstance(frequencies, list) or len(frequencies) != len(resolved_node.actions):
        frequencies = [1.0 / len(resolved_node.actions)] * len(resolved_node.actions)
        frequency_fallback = True

    action_evs, ev_source, ev_unit = extract_action_evs(resolved_node, hero_combo, situation)
    evaluations = real_node_evaluations(resolved_node, frequencies, situation, action_evs)
    has_ev_like_fields = contains_ev_fields(resolved_node.raw_node)
    has_real_ev = action_evs is not None
    hero_combo_resolution = "found" if hero_combo else "missing_from_strategy"
    if has_real_ev:
        ev_unavailable_reason = None
    elif not hero_combo:
        ev_unavailable_reason = "hero_combo_missing_from_strategy"
    elif not has_ev_like_fields:
        ev_unavailable_reason = "node_has_no_ev_like_fields"
    else:
        ev_unavailable_reason = "ev_field_shape_not_supported"
    metadata = {
        "solver_output_schema": "texas_solver_tree_json",
        "node_path": path,
        "node_type": resolved_node.node_type,
        "node_player": resolved_node.player,
        "node_resolution": resolution,
        "hero_combo": hero_combo,
        "requested_hero_combo": "".join(situation.hero_cards),
        "hero_combo_resolution": hero_combo_resolution,
        "has_real_ev": has_real_ev,
        "has_approx_ev": False,
        "has_ev_like_fields": has_ev_like_fields,
        "has_real_frequencies": not frequency_fallback,
        "ev_source": ev_source,
        "ev_unavailable_reason": ev_unavailable_reason,
        "ev_unit": ev_unit,
        "frequency_source": "texas_solver_strategy" if not frequency_fallback else "uniform_fallback",
        "strategy_source": "node_strategy",
    }
    if has_real_ev:
        explanation = (
            "TexasSolver real output parsed at the resolved action node. "
            "The result includes action EV values for the hero combo, so actions are ranked by EV."
        )
    else:
        explanation = (
            "TexasSolver real output parsed at the resolved action node. "
            "The MVP extracts GTO action frequencies for the hero combo. "
            "Real EV per action is not present in the current dump format, so EV is shown as unavailable."
        )
    return TexasSolverDecision(evaluations=evaluations, metadata=metadata, explanation=explanation)


def parse_texas_solver_sample_actions(payload: Any, situation: PokerSituation) -> List[ActionEvaluation]:
    return parse_texas_solver_decision(payload, situation).evaluations


def parse_node(raw_node: Dict[str, Any]) -> TexasSolverNode:
    strategy = raw_node.get("strategy", {})
    combo_strategy = strategy.get("strategy", {}) if isinstance(strategy, dict) else {}
    strategy_actions = strategy.get("actions", raw_node.get("actions", [])) if isinstance(strategy, dict) else []
    return TexasSolverNode(
        node_type=str(raw_node.get("node_type", "action_node")),
        actions=[str(action) for action in raw_node.get("actions", [])],
        player=raw_node.get("player") if isinstance(raw_node.get("player"), int) else None,
        children=raw_node.get("childrens", {}) if isinstance(raw_node.get("childrens"), dict) else {},
        dealcards=raw_node.get("dealcards", {}) if isinstance(raw_node.get("dealcards"), dict) else {},
        strategy_actions=[str(action) for action in strategy_actions],
        combo_strategy=combo_strategy if isinstance(combo_strategy, dict) else {},
        raw_node=raw_node,
    )


def find_decision_node(root: TexasSolverNode, situation: PokerSituation) -> Tuple[TexasSolverNode, str, str]:
    node = root
    path = "root"
    chance_cards_used = 0
    for item in situation.action_history:
        node, path, resolution, chance_cards_used = resolve_chance_node(node, path, situation, item.street.value, chance_cards_used)
        if resolution != "resolved":
            return node, path, resolution
        if item.street.value not in _streets_until(situation.street.value):
            continue
        if item.action_type not in {ActionType.FOLD, ActionType.CHECK, ActionType.CALL, ActionType.BET, ActionType.RAISE, ActionType.ALL_IN}:
            continue
        expected_player = _solver_player_for_seat(item.player_seat, situation)
        if node.player is not None and expected_player != node.player:
            continue
        match = match_action(node.actions, item.action_type, item.amount)
        if match is None:
            return node, path, f"action_not_found:{item.action_type.value}:{item.amount:g}"
        child = node.children.get(match)
        if not isinstance(child, dict):
            return node, path, f"action_child_not_found:{match}"
        path = f"{path}/{match}"
        node = parse_node(child)
        if node.node_type == "chance_node":
            node, path, resolution, chance_cards_used = resolve_chance_node(node, path, situation, situation.street.value, chance_cards_used)
            if resolution != "resolved":
                return node, path, resolution
    node, path, resolution, chance_cards_used = resolve_chance_node(node, path, situation, situation.street.value, chance_cards_used)
    return node, path, resolution


def resolve_chance_node(
    node: TexasSolverNode,
    path: str,
    situation: PokerSituation,
    target_street: str,
    chance_cards_used: int,
) -> Tuple[TexasSolverNode, str, str, int]:
    while node.node_type == "chance_node":
        next_card = _next_chance_card(situation.board_cards, chance_cards_used)
        if next_card is None:
            return node, path, "chance_card_not_available", chance_cards_used
        child = node.dealcards.get(next_card)
        if not isinstance(child, dict):
            normalized = {_normalize_card_key(card): card for card in node.dealcards}
            matched_key = normalized.get(_normalize_card_key(next_card))
            child = node.dealcards.get(matched_key) if matched_key is not None else None
        if not isinstance(child, dict):
            return node, path, f"chance_card_not_found:{next_card}", chance_cards_used
        path = f"{path}/Chance:{next_card}"
        node = parse_node(child)
        chance_cards_used += 1
        if target_street == "flop":
            return node, path, "resolved", chance_cards_used
        if target_street == "turn" and chance_cards_used >= 1:
            return node, path, "resolved", chance_cards_used
        if target_street == "river" and chance_cards_used >= 2:
            return node, path, "resolved", chance_cards_used
    return node, path, "resolved", chance_cards_used


def match_action(actions: List[str], action_type: ActionType, amount: float) -> Optional[str]:
    target_type = _action_type_name(action_type)
    candidates = [(action, _parse_real_action(action)) for action in actions]
    typed = [(action, parsed_amount) for action, (parsed_type, parsed_amount) in candidates if parsed_type == target_type]
    if not typed:
        return None
    if target_type in {LegalActionType.CHECK, LegalActionType.CALL, LegalActionType.FOLD}:
        return typed[0][0]
    matched_action, matched_amount = min(typed, key=lambda item: abs(item[1] - amount))
    tolerance = max(0.5, abs(amount) * 0.2)
    return matched_action if abs(matched_amount - amount) <= tolerance else None


def real_node_evaluations(
    node: TexasSolverNode,
    frequencies: List[float],
    situation: PokerSituation,
    action_evs: Optional[List[float]] = None,
) -> List[ActionEvaluation]:
    if action_evs is not None:
        best_index = max(range(len(action_evs)), key=lambda item: float(action_evs[item]))
    else:
        best_index = max(range(len(frequencies)), key=lambda item: float(frequencies[item]))
    evaluations = []
    for index, action in enumerate(node.actions):
        action_type, amount = _parse_real_action(str(action))
        if action_type == LegalActionType.CALL and amount <= 0:
            amount = calculate_amount_to_call(situation)
        frequency_percent = round(float(frequencies[index]) * 100.0, 2)
        ev_bb = round(float(action_evs[index]), 4) if action_evs is not None else 0.0
        pot_bb = max(situation.pot_size / situation.big_blind, 1.0)
        evaluations.append(
            ActionEvaluation(
                action_type=action_type,
                amount=amount,
                label=_label(action_type, amount, situation),
                ev_bb=ev_bb,
                profitability_percent=round((ev_bb / pot_bb) * 100.0, 2) if action_evs is not None else 0.0,
                frequency_percent=frequency_percent,
                verdict=Verdict.BEST if index == best_index else _verdict(ev_bb) if action_evs is not None else Verdict.MIXED,
            )
        )
    return evaluations


def extract_action_evs(
    node: TexasSolverNode,
    hero_combo: Optional[str],
    situation: PokerSituation,
) -> Tuple[Optional[List[float]], str, Optional[str]]:
    values, field_name = _find_action_ev_values(node.raw_node, hero_combo)
    if values is None or len(values) != len(node.actions):
        return None, "not_available", None

    if field_name == "action_evs_bb":
        return [float(value) for value in values], "texas_solver_action_evs", "bb"

    big_blind = max(float(situation.big_blind), 1e-9)
    return [round(float(value) / big_blind, 6) for value in values], "texas_solver_action_evs", "solver_units_normalized_to_bb"


def _find_action_ev_values(raw_node: Dict[str, Any], hero_combo: Optional[str]) -> Tuple[Optional[List[float]], Optional[str]]:
    containers = [raw_node]
    strategy = raw_node.get("strategy")
    if isinstance(strategy, dict):
        containers.append(strategy)

    for container in containers:
        for key in ACTION_EV_KEYS:
            value = container.get(key)
            values = _coerce_ev_values(value, hero_combo)
            if values is not None:
                return values, key
    return None, None


def _coerce_ev_values(value: Any, hero_combo: Optional[str]) -> Optional[List[float]]:
    if isinstance(value, list) and all(isinstance(item, (int, float)) for item in value):
        return [float(item) for item in value]
    if isinstance(value, dict):
        if hero_combo:
            direct = value.get(hero_combo)
            if isinstance(direct, list) and all(isinstance(item, (int, float)) for item in direct):
                return [float(item) for item in direct]
            normalized = {_normalize_combo(str(candidate)): candidate for candidate in value}
            matched_key = normalized.get(_normalize_combo(hero_combo))
            if matched_key is not None:
                matched = value.get(matched_key)
                if isinstance(matched, list) and all(isinstance(item, (int, float)) for item in matched):
                    return [float(item) for item in matched]
        generic = value.get("values")
        if isinstance(generic, list) and all(isinstance(item, (int, float)) for item in generic):
            return [float(item) for item in generic]
    return None


def find_hero_combo(combo_strategy: Dict[str, Any], hero_cards: List[str]) -> Optional[str]:
    first, second = hero_cards
    candidates = {first + second, second + first}
    for candidate in candidates:
        if candidate in combo_strategy:
            return candidate
    normalized = {_normalize_combo(candidate): candidate for candidate in combo_strategy}
    return normalized.get(_normalize_combo(first + second))


def contains_ev_fields(value: Any) -> bool:
    if isinstance(value, dict):
        if any(str(key).lower() in EV_KEYS for key in value):
            return True
        return any(contains_ev_fields(item) for item in value.values())
    if isinstance(value, list):
        return any(contains_ev_fields(item) for item in value)
    return False


def _fixture_decision(payload: Any, situation: PokerSituation) -> TexasSolverDecision:
    actions = payload.get("actions") if isinstance(payload, dict) else None
    if not isinstance(actions, list):
        raise ValueError("TexasSolver output fixture must contain actions list")
    evaluations = [_parse_fixture_action(action, situation) for action in actions]
    return TexasSolverDecision(
        evaluations=evaluations,
        metadata={
            "solver_output_schema": "fixture_actions",
            "has_real_ev": True,
            "has_real_frequencies": True,
            "ev_source": "fixture",
            "frequency_source": "fixture",
            "node_path": "fixture",
        },
        explanation="Result received from fixture-shaped TexasSolver output.",
    )


def _solver_player_for_seat(seat: int, situation: PokerSituation) -> int:
    player = next((item for item in situation.players if item.seat == seat), None)
    position = (player.position or "").upper() if player else ""
    if position in {"BB", "OOP"}:
        return 1
    if position in {"BTN", "IP"}:
        return 0
    return 0 if seat == situation.hero_seat else 1


def _streets_until(street: str) -> set[str]:
    order = ["flop", "turn", "river"]
    if street not in order:
        return {street}
    return set(order[: order.index(street) + 1])


def _next_chance_card(board_cards: List[str], chance_cards_used: int) -> Optional[str]:
    index = 3 + chance_cards_used
    if index >= len(board_cards):
        return None
    return board_cards[index]


def _normalize_card_key(card: str) -> str:
    return card.strip().lower()


def _action_type_name(action_type: ActionType) -> LegalActionType:
    mapping = {
        ActionType.FOLD: LegalActionType.FOLD,
        ActionType.CHECK: LegalActionType.CHECK,
        ActionType.CALL: LegalActionType.CALL,
        ActionType.BET: LegalActionType.BET,
        ActionType.RAISE: LegalActionType.RAISE,
        ActionType.ALL_IN: LegalActionType.ALL_IN,
    }
    return mapping[action_type]


def _normalize_combo(combo: str) -> str:
    if len(combo) != 4:
        return combo
    cards = [combo[:2], combo[2:]]
    return "".join(sorted(cards))


def _parse_real_action(action: str) -> Tuple[LegalActionType, float]:
    parts = action.lower().split()
    name = parts[0]
    amount = float(parts[1]) if len(parts) > 1 else 0.0
    if name == "check":
        return LegalActionType.CHECK, amount
    if name == "call":
        return LegalActionType.CALL, amount
    if name == "fold":
        return LegalActionType.FOLD, amount
    if name == "bet":
        return LegalActionType.BET, amount
    if name == "raise":
        return LegalActionType.RAISE, amount
    if name in {"allin", "all-in"}:
        return LegalActionType.ALL_IN, amount
    raise ValueError(f"Unsupported TexasSolver action: {action}")


def _parse_fixture_action(action: Any, situation: PokerSituation) -> ActionEvaluation:
    action_type = LegalActionType(str(action["action_type"]))
    ev_bb = float(action["ev_bb"])
    amount = float(action.get("amount", 0.0))
    pot_bb = max(situation.pot_size / situation.big_blind, 1.0)
    return ActionEvaluation(
        action_type=action_type,
        amount=amount,
        label=str(action.get("label") or _label(action_type, amount, situation)),
        ev_bb=ev_bb,
        profitability_percent=round((ev_bb / pot_bb) * 100.0, 2),
        frequency_percent=float(action["frequency_percent"]),
        verdict=_verdict(ev_bb),
    )


def _label(action_type: LegalActionType, amount: float, situation: PokerSituation) -> str:
    if action_type == LegalActionType.CHECK:
        return "Check"
    if action_type == LegalActionType.BET:
        return f"Bet {round(amount / max(situation.pot_size, 1.0) * 100)}% pot"
    if action_type == LegalActionType.CALL:
        return f"Call {amount:g}"
    if action_type == LegalActionType.RAISE:
        return f"Raise {amount:g}"
    if action_type == LegalActionType.ALL_IN:
        return f"All-in {amount:g}"
    return "Fold"


def _verdict(ev_bb: float) -> Verdict:
    if ev_bb >= 0.18:
        return Verdict.BEST
    if ev_bb >= 0.05:
        return Verdict.PLUS_EV
    if ev_bb >= -0.05:
        return Verdict.MIXED
    if ev_bb >= -0.35:
        return Verdict.MINUS_EV
    return Verdict.BAD
