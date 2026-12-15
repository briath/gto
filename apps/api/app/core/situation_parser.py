from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

from pydantic import ValidationError

from app.models.schemas import ActionHistoryItem, ActionType, Player, PokerSituation, Street


CARD_RE = re.compile(r"([2-9TJQKA])\s*([cdhs])", re.IGNORECASE)
POSITION_RE = re.compile(r"\b(BTN|SB|BB|CO|HJ|UTG|MP)\b", re.IGNORECASE)
NUMBER_RE = r"(\d+(?:\.\d+)?)"
POSITIONS = ["BTN", "SB", "BB", "CO", "HJ", "UTG", "MP"]
BOARD_COUNTS = {
    Street.PREFLOP: 0,
    Street.FLOP: 3,
    Street.TURN: 4,
    Street.RIVER: 5,
}


def parse_situation_text(text: str, defaults: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    defaults = defaults or {}
    normalized_text = _normalize_text(text)
    warnings: List[str] = []
    missing_fields: List[str] = []

    street = _parse_street(normalized_text, defaults.get("street"))
    hero_position = _parse_hero_position(normalized_text, defaults.get("hero_position"))
    villain_position = _parse_villain_position(normalized_text, hero_position, defaults.get("villain_position"))
    hero_cards = _parse_hero_cards(normalized_text)
    board_cards = _parse_board_cards(normalized_text, street)
    hero_stack = _parse_stack(normalized_text, hero_position) or _parse_stack(normalized_text, "hero") or defaults.get("hero_stack")
    villain_stack = (
        _parse_stack(normalized_text, villain_position)
        or _parse_stack(normalized_text, "villain")
        or defaults.get("villain_stack")
    )
    pot_size = _parse_amount(normalized_text, [r"\bpot\s*(?:is|=|:)?\s*", r"\bpot\s+"]) or defaults.get("pot_size")
    amount_to_call = _parse_amount(normalized_text, [r"\bto\s+call\s*", r"\bcall\s+amount\s*", r"\bfacing\s*"]) or defaults.get("to_call", 0)

    _collect_missing(missing_fields, "hero_cards", len(hero_cards) == 2)
    _collect_missing(missing_fields, "board_cards", len(board_cards) == BOARD_COUNTS[street])
    _collect_missing(missing_fields, "hero_position", bool(hero_position))
    _collect_missing(missing_fields, "villain_position", bool(villain_position))
    _collect_missing(missing_fields, "hero_stack", hero_stack is not None)
    _collect_missing(missing_fields, "villain_stack", villain_stack is not None)
    _collect_missing(missing_fields, "pot_size", pot_size is not None)

    if len(board_cards) != BOARD_COUNTS[street]:
        warnings.append(f"{street.value} requires {BOARD_COUNTS[street]} board cards, parsed {len(board_cards)}.")

    situation = None
    errors: List[str] = []
    if not missing_fields:
        try:
            situation = PokerSituation(
                hero_cards=hero_cards,
                board_cards=board_cards,
                players=[
                    Player(seat=0, stack=float(hero_stack), is_active=True, position=hero_position),
                    Player(seat=1, stack=float(villain_stack), is_active=True, position=villain_position),
                ],
                hero_seat=0,
                acting_seat=0,
                button_seat=0 if hero_position == "BTN" else 1 if villain_position == "BTN" else 0,
                small_blind=float(defaults.get("small_blind", 0.5)),
                big_blind=float(defaults.get("big_blind", 1.0)),
                ante=float(defaults.get("ante", 0.0)),
                pot_size=float(pot_size),
                current_bet=float(amount_to_call or 0),
                street=street,
                action_history=_parse_action_history(normalized_text, street, float(amount_to_call or 0)),
                tournament_context={
                    "stage": defaults.get("tournament_stage", _parse_tournament_stage(normalized_text)),
                    "raw_text": text,
                },
            )
        except (ValidationError, ValueError) as exc:
            errors.append(str(exc))
            warnings.append("Parsed fields did not pass PokerSituation validation.")
    confidence = _parse_confidence(missing_fields, warnings, errors)
    return {
        "valid": situation is not None and not errors,
        "situation": situation,
        "confidence": confidence,
        "confidence_level": _confidence_level(confidence, bool(errors)),
        "warnings": warnings,
        "missing_fields": missing_fields,
        "errors": errors,
        "parsed_fields": {
            "hero_cards": hero_cards,
            "board_cards": board_cards,
            "street": street.value,
            "hero_position": hero_position,
            "villain_position": villain_position,
            "hero_stack": hero_stack,
            "villain_stack": villain_stack,
            "pot_size": pot_size,
            "to_call": amount_to_call or 0,
        },
    }


def _normalize_text(text: str) -> str:
    replacements = {
        "♣": "c",
        "♦": "d",
        "♥": "h",
        "♠": "s",
        "руб": "",
        "бб": "bb",
        "банк": "pot",
        "флоп": "flop",
        "терн": "turn",
        "ривер": "river",
        "чек": "check",
    }
    value = text
    for source, target in replacements.items():
        value = value.replace(source, target)
    return value


def _parse_street(text: str, default: Optional[str]) -> Street:
    lowered = text.lower()
    if "river" in lowered:
        return Street.RIVER
    if "turn" in lowered:
        return Street.TURN
    if "flop" in lowered:
        return Street.FLOP
    if "preflop" in lowered:
        return Street.PREFLOP
    return Street(default or "flop")


def _parse_hero_position(text: str, default: Optional[str]) -> str:
    match = re.search(r"\bhero\s+(BTN|SB|BB|CO|HJ|UTG|MP)\b", text, re.IGNORECASE)
    if match:
        return match.group(1).upper()
    match = re.search(r"\b(BTN|SB|BB|CO|HJ|UTG|MP)\s+(?:hero|with|has)\b", text, re.IGNORECASE)
    if match:
        return match.group(1).upper()
    if default:
        return str(default).upper()
    positions = _positions_in_text(text)
    return positions[0] if positions else "BTN"


def _parse_villain_position(text: str, hero_position: str, default: Optional[str]) -> str:
    if default:
        return str(default).upper()
    positions = [position for position in _positions_in_text(text) if position != hero_position]
    return positions[0] if positions else "BB"


def _positions_in_text(text: str) -> List[str]:
    found: List[str] = []
    for match in POSITION_RE.finditer(text):
        position = match.group(1).upper()
        if position not in found:
            found.append(position)
    return found


def _parse_hero_cards(text: str) -> List[str]:
    hero_slice = text
    hero_match = re.search(r"\b(?:hero\s+)?(?:BTN|SB|BB|CO|HJ|UTG|MP)?\s*(?:hero\s+)?", text, re.IGNORECASE)
    if hero_match:
        hero_slice = text[hero_match.end() : hero_match.end() + 20]
    cards = _cards_from_text(hero_slice)
    if len(cards) >= 2:
        return cards[:2]
    all_cards = _cards_from_text(text)
    return all_cards[:2]


def _parse_board_cards(text: str, street: Street) -> List[str]:
    expected = BOARD_COUNTS[street]
    if expected == 0:
        return []
    keywords = ["flop", "turn", "river", "board"]
    for keyword in keywords:
        match = re.search(rf"\b{keyword}\b", text, re.IGNORECASE)
        if match:
            cards = _cards_from_text(text[match.end() : match.end() + 40])
            if len(cards) >= expected:
                return cards[:expected]
    return _cards_from_text(text)[2 : 2 + expected]


def _cards_from_text(text: str) -> List[str]:
    cards: List[str] = []
    for rank, suit in CARD_RE.findall(text):
        card = f"{rank.upper()}{suit.lower()}"
        if card not in cards:
            cards.append(card)
    return cards


def _parse_stack(text: str, label: str) -> Optional[float]:
    patterns = [
        rf"\b{re.escape(label)}\b[^\n.;,]{{0,24}}?{NUMBER_RE}\s*bb\b",
        rf"\b{re.escape(label)}\b[^\n.;,]{{0,24}}?\bstack\s*{NUMBER_RE}\b",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return float(match.group(1))
    return None


def _parse_amount(text: str, prefixes: List[str]) -> Optional[float]:
    for prefix in prefixes:
        match = re.search(prefix + NUMBER_RE + r"\s*(?:bb)?\b", text, re.IGNORECASE)
        if match:
            return float(match.group(1))
    return None


def _parse_action_history(text: str, street: Street, amount_to_call: float) -> List[ActionHistoryItem]:
    if street == Street.PREFLOP:
        return []
    if amount_to_call > 0:
        return [ActionHistoryItem(player_seat=1, street=street, action_type=ActionType.BET, amount=amount_to_call)]
    if re.search(r"\b(BB|SB|BTN|CO|HJ|UTG|MP|villain)\b[^\n.;,]{0,16}\bcheck\b", text, re.IGNORECASE):
        return [ActionHistoryItem(player_seat=1, street=street, action_type=ActionType.CHECK, amount=0)]
    return []


def _parse_tournament_stage(text: str) -> str:
    lowered = text.lower()
    for stage in ["early", "middle", "bubble", "itm", "final"]:
        if stage in lowered:
            return stage
    return "unknown"


def _collect_missing(missing_fields: List[str], field: str, present: bool) -> None:
    if not present:
        missing_fields.append(field)


def _parse_confidence(missing_fields: List[str], warnings: List[str], errors: List[str]) -> float:
    if errors:
        return 0.0
    score = 1.0 - len(missing_fields) * 0.12 - len(warnings) * 0.08
    return round(max(0.0, min(score, 1.0)), 4)


def _confidence_level(confidence: float, has_errors: bool) -> str:
    if has_errors or confidence <= 0:
        return "invalid"
    if confidence >= 0.9:
        return "high"
    if confidence >= 0.55:
        return "medium"
    return "low"
