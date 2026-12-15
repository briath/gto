from __future__ import annotations

from itertools import combinations
from typing import Iterable, List

from app.core.board_generator import DECK, RANK_VALUE, SUITS


SUPPORTED_RUNOUT_TEXTURES = {
    "blank",
    "brick",
    "overcard",
    "flush_completing",
    "straight_completing",
    "pairing_board",
    "low_card",
    "broadway",
    "same_suit",
}


def classify_runout_card(previous_board: List[str], card: str) -> List[str]:
    if card in previous_board:
        raise ValueError("Runout card cannot already be on the board.")
    if len(previous_board) not in {3, 4}:
        raise ValueError("Runout classifier supports turn and river cards only.")

    tags: list[str] = []
    ranks = [item[0] for item in previous_board]
    suits = [item[1] for item in previous_board]
    values = [RANK_VALUE[item[0]] for item in previous_board]
    value = RANK_VALUE[card[0]]

    if card[0] in ranks:
        tags.append("pairing_board")
    if value > max(values):
        tags.append("overcard")
    if value <= 8:
        tags.append("low_card")
    if value >= 10:
        tags.append("broadway")
    if card[1] in suits:
        tags.append("same_suit")
    if suits.count(card[1]) >= 2:
        tags.append("flush_completing")
    if _completes_straight(previous_board, card):
        tags.append("straight_completing")

    scary = {"overcard", "flush_completing", "straight_completing", "pairing_board"}
    if not scary.intersection(tags):
        tags.append("blank")
    if tags == ["low_card"] or set(tags).issubset({"low_card", "same_suit", "blank"}):
        tags.append("brick")
    return sorted(set(tags))


def generate_turn_runouts(flop_board: List[str], textures: Iterable[str], max_runouts: int) -> List[tuple[List[str], List[str]]]:
    if len(flop_board) != 3:
        raise ValueError("Turn runouts require exactly 3 flop cards.")
    requested = _requested_textures(textures)
    results: list[tuple[list[str], list[str]]] = []
    for card in DECK:
        if card in flop_board:
            continue
        tags = classify_runout_card(flop_board, card)
        if requested.intersection(tags):
            results.append((flop_board + [card], tags))
        if len(results) >= max_runouts:
            break
    return results


def generate_river_runouts(turn_board: List[str], textures: Iterable[str], max_runouts: int) -> List[tuple[List[str], List[str]]]:
    if len(turn_board) != 4:
        raise ValueError("River runouts require exactly 4 board cards.")
    requested = _requested_textures(textures)
    results: list[tuple[list[str], list[str]]] = []
    for card in DECK:
        if card in turn_board:
            continue
        tags = classify_runout_card(turn_board, card)
        if requested.intersection(tags):
            results.append((turn_board + [card], tags))
        if len(results) >= max_runouts:
            break
    return results


def generate_river_boards_from_flop(flop_board: List[str], textures: Iterable[str], max_runouts: int) -> List[tuple[List[str], List[str]]]:
    if len(flop_board) != 3:
        raise ValueError("River boards require exactly 3 flop cards.")
    requested = _requested_textures(textures)
    results: list[tuple[list[str], list[str]]] = []
    available = [card for card in DECK if card not in flop_board]
    for turn_card, river_card in combinations(available, 2):
        turn_tags = classify_runout_card(flop_board, turn_card)
        river_tags = classify_runout_card(flop_board + [turn_card], river_card)
        combined_tags = sorted(set(turn_tags + river_tags))
        if requested.intersection(combined_tags):
            results.append((flop_board + [turn_card, river_card], combined_tags))
        if len(results) >= max_runouts:
            break
    return results


def _requested_textures(textures: Iterable[str]) -> set[str]:
    requested = set(textures)
    if not requested:
        raise ValueError("At least one runout texture is required.")
    unknown = requested.difference(SUPPORTED_RUNOUT_TEXTURES)
    if unknown:
        raise ValueError(f"Unsupported runout texture: {sorted(unknown)[0]}")
    return requested


def _completes_straight(previous_board: List[str], card: str) -> bool:
    values = {RANK_VALUE[item[0]] for item in previous_board + [card]}
    if RANK_VALUE["A"] in values:
        values.add(1)
    before = {RANK_VALUE[item[0]] for item in previous_board}
    if RANK_VALUE["A"] in before:
        before.add(1)
    for start in range(1, 11):
        window = set(range(start, start + 5))
        if window.issubset(values) and not window.issubset(before):
            return True
    return False
