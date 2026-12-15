from __future__ import annotations

from itertools import combinations
from typing import Iterable, List


RANKS = "23456789TJQKA"
RANK_VALUE = {rank: index for index, rank in enumerate(RANKS, start=2)}
SUITS = "cdhs"
DECK = [f"{rank}{suit}" for rank in RANKS for suit in SUITS]


def classify_board_texture(board: List[str]) -> List[str]:
    if len(board) != 3:
        raise ValueError("Only flop boards are supported by the phase 18 texture classifier.")
    ranks = [card[0] for card in board]
    suits = [card[1] for card in board]
    values = sorted([RANK_VALUE[rank] for rank in ranks], reverse=True)
    unique_ranks = set(ranks)
    unique_suits = set(suits)
    tags: list[str] = []

    if len(unique_ranks) < 3:
        tags.append("paired")
    if len(unique_suits) == 1:
        tags.append("monotone")
    elif len(unique_suits) == 2:
        tags.append("two_tone")
    else:
        tags.append("rainbow")

    gaps = [values[index] - values[index + 1] for index in range(len(values) - 1)]
    connected = max(gaps) <= 2
    broadway_count = len([value for value in values if value >= 10])
    low_count = len([value for value in values if value <= 8])

    if connected:
        tags.append("connected")
    else:
        tags.append("disconnected")
    if broadway_count >= 2:
        tags.append("broadway")
    if low_count == 3:
        tags.append("low")

    if "paired" not in tags and "monotone" not in tags and not connected and broadway_count <= 1:
        tags.append("dry")
    if "monotone" in tags or "two_tone" in tags or connected or broadway_count >= 2:
        tags.append("wet")
    return sorted(set(tags))


def generate_flop_boards(textures: Iterable[str], max_boards: int) -> List[List[str]]:
    requested = set(textures)
    if not requested:
        raise ValueError("At least one board texture is required.")
    boards: list[list[str]] = []
    seen_keys: set[str] = set()
    for combo in combinations(DECK, 3):
        board = sorted(combo, key=_card_sort_key, reverse=True)
        board_key = ",".join(board)
        if board_key in seen_keys:
            continue
        tags = set(classify_board_texture(board))
        if requested.intersection(tags):
            boards.append(board)
            seen_keys.add(board_key)
        if len(boards) >= max_boards:
            break
    return boards


def _card_sort_key(card: str) -> tuple[int, int]:
    return (RANK_VALUE[card[0]], SUITS.index(card[1]))
