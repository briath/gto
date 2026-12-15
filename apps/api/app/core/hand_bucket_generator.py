from __future__ import annotations

from itertools import combinations
from typing import Iterable, List, Optional

from app.core.board_generator import DECK, RANK_VALUE, SUITS
from app.core.range_utils import hand_in_range


SUPPORTED_HERO_BUCKETS = {
    "overpair",
    "top_pair",
    "middle_pair",
    "bottom_pair",
    "set",
    "two_pair",
    "full_house_or_trips",
    "flush_draw",
    "straight_draw",
    "combo_draw",
    "overcards",
    "gutshot",
    "open_ended_straight_draw",
    "backdoor_flush_draw",
    "backdoor_straight_draw",
    "nut_flush_draw",
    "second_pair",
    "third_pair",
    "no_made_hand",
    "ace_high",
    "air",
}


def classify_hero_hand(hero_cards: List[str], board: List[str]) -> List[str]:
    if len(hero_cards) != 2:
        raise ValueError("Hero hand must contain exactly 2 cards.")
    if len(board) != 3:
        raise ValueError("Only flop hero buckets are supported.")
    if set(hero_cards).intersection(board):
        raise ValueError("Hero cards cannot overlap with board cards.")

    hero_ranks = [card[0] for card in hero_cards]
    board_ranks = [card[0] for card in board]
    hero_values = [RANK_VALUE[rank] for rank in hero_ranks]
    board_values = sorted([RANK_VALUE[rank] for rank in board_ranks], reverse=True)
    tags: list[str] = []

    pair_matches = [rank for rank in hero_ranks if rank in board_ranks]
    if hero_ranks[0] == hero_ranks[1] and hero_values[0] > max(board_values):
        tags.append("overpair")
    if len(pair_matches) == 2 and pair_matches[0] != pair_matches[1]:
        tags.append("two_pair")
    if any(board_ranks.count(rank) == 2 for rank in hero_ranks):
        tags.append("full_house_or_trips")
    if hero_ranks[0] == hero_ranks[1] and hero_ranks[0] in board_ranks:
        tags.append("set")
    if pair_matches:
        matched_values = [RANK_VALUE[rank] for rank in pair_matches]
        if max(matched_values) == board_values[0]:
            tags.append("top_pair")
        elif max(matched_values) == board_values[1]:
            tags.append("middle_pair")
            tags.append("second_pair")
        elif max(matched_values) == board_values[2]:
            tags.append("bottom_pair")
            tags.append("third_pair")

    suit_counts = {suit: len([card for card in board + hero_cards if card[1] == suit]) for suit in SUITS}
    if max(suit_counts.values()) >= 4:
        tags.append("flush_draw")
    if _has_nut_flush_draw(hero_cards, board):
        tags.append("nut_flush_draw")
    if _has_backdoor_flush_draw(hero_cards, board):
        tags.append("backdoor_flush_draw")

    draw_type = _straight_draw_type(hero_cards + board)
    if draw_type:
        tags.append("straight_draw")
        tags.append(draw_type)
    if _has_backdoor_straight_draw(hero_cards + board):
        tags.append("backdoor_straight_draw")
    if "flush_draw" in tags and "straight_draw" in tags:
        tags.append("combo_draw")
    if not pair_matches and all(value > board_values[0] for value in hero_values):
        tags.append("overcards")
    if not pair_matches and max(hero_values) == RANK_VALUE["A"]:
        tags.append("ace_high")
    if not pair_matches:
        tags.append("no_made_hand")
    made_or_draw_tags = {
        "overpair",
        "top_pair",
        "middle_pair",
        "bottom_pair",
        "second_pair",
        "third_pair",
        "set",
        "two_pair",
        "full_house_or_trips",
        "flush_draw",
        "straight_draw",
        "combo_draw",
        "gutshot",
        "open_ended_straight_draw",
        "nut_flush_draw",
    }
    if "no_made_hand" in tags and not made_or_draw_tags.intersection(tags):
        tags.append("air")
    if not tags or tags == ["ace_high"]:
        tags.append("air")
    return sorted(set(tags))


def generate_hero_hands_for_board(
    board: List[str],
    buckets: Iterable[str],
    hands_per_board: int,
    allowed_range: Optional[str] = None,
) -> List[tuple[List[str], List[str]]]:
    requested = set(buckets)
    unknown = requested.difference(SUPPORTED_HERO_BUCKETS)
    if unknown:
        raise ValueError(f"Unsupported hero bucket: {sorted(unknown)[0]}")
    available_deck = [card for card in DECK if card not in board]
    hands: list[tuple[list[str], list[str]]] = []
    seen: set[str] = set()
    for combo in combinations(available_deck, 2):
        hero_cards = sorted(combo, key=_card_sort_key, reverse=True)
        key = ",".join(hero_cards)
        if key in seen:
            continue
        if allowed_range and not hand_in_range(hero_cards, allowed_range):
            continue
        tags = classify_hero_hand(hero_cards, board)
        if requested.intersection(tags):
            hands.append((hero_cards, tags))
            seen.add(key)
        if len(hands) >= hands_per_board:
            break
    return hands


def _straight_draw_type(cards: List[str]) -> Optional[str]:
    values = {RANK_VALUE[card[0]] for card in cards}
    if RANK_VALUE["A"] in values:
        values.add(1)
    for start in range(1, 11):
        window = set(range(start, start + 5))
        present = window.intersection(values)
        if len(present) >= 4:
            missing = sorted(window.difference(present))
            if len(missing) == 1 and missing[0] in {start, start + 4}:
                return "open_ended_straight_draw"
            return "gutshot"
    return None


def _has_backdoor_flush_draw(hero_cards: List[str], board: List[str]) -> bool:
    for suit in SUITS:
        if len([card for card in hero_cards if card[1] == suit]) >= 1 and len([card for card in board if card[1] == suit]) >= 1:
            total = len([card for card in hero_cards + board if card[1] == suit])
            if total == 3:
                return True
    return False


def _has_nut_flush_draw(hero_cards: List[str], board: List[str]) -> bool:
    if not any(card[0] == "A" for card in hero_cards):
        return False
    ace_suits = {card[1] for card in hero_cards if card[0] == "A"}
    return any(len([card for card in hero_cards + board if card[1] == suit]) >= 4 for suit in ace_suits)


def _has_backdoor_straight_draw(cards: List[str]) -> bool:
    values = {RANK_VALUE[card[0]] for card in cards}
    if RANK_VALUE["A"] in values:
        values.add(1)
    for start in range(1, 11):
        if len(set(range(start, start + 5)).intersection(values)) >= 3:
            return True
    return False


def _card_sort_key(card: str) -> tuple[int, int]:
    return (RANK_VALUE[card[0]], SUITS.index(card[1]))
