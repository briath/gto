from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import List


RANK_ORDER = "23456789TJQKA"
BROADWAY_RANKS = set("TJQKA")


@dataclass(frozen=True)
class BoardTexture:
    paired: bool
    trips: bool
    monotone: bool
    two_tone: bool
    rainbow: bool
    connectedness: str
    high_card_rank: str
    broadway_count: int
    texture_key: str


def rank_value(card: str) -> int:
    return RANK_ORDER.index(card[0])


def classify_board_texture(board_cards: List[str]) -> BoardTexture:
    if not board_cards:
        return BoardTexture(
            paired=False,
            trips=False,
            monotone=False,
            two_tone=False,
            rainbow=False,
            connectedness="none",
            high_card_rank="none",
            broadway_count=0,
            texture_key="no-board",
        )

    ranks = [card[0] for card in board_cards]
    suits = [card[1] for card in board_cards]
    rank_counts = Counter(ranks)
    suit_counts = Counter(suits)

    paired = any(count == 2 for count in rank_counts.values())
    trips = any(count >= 3 for count in rank_counts.values())
    monotone = len(board_cards) >= 3 and len(suit_counts) == 1
    two_tone = len(board_cards) >= 3 and max(suit_counts.values()) == 2
    rainbow = len(board_cards) >= 3 and len(suit_counts) == len(board_cards)

    values = sorted({rank_value(card) for card in board_cards}, reverse=True)
    high_card_rank = RANK_ORDER[values[0]]
    broadway_count = sum(1 for rank in ranks if rank in BROADWAY_RANKS)

    max_gap = 0
    if len(values) >= 2:
        gaps = [values[i] - values[i + 1] for i in range(len(values) - 1)]
        max_gap = max(gaps)
    if len(values) >= 3 and max_gap <= 2:
        connectedness = "high"
    elif len(values) >= 3 and max_gap <= 4:
        connectedness = "medium"
    elif len(values) >= 2 and max_gap <= 2:
        connectedness = "medium"
    else:
        connectedness = "low"

    if monotone:
        suit_key = "monotone"
    elif two_tone:
        suit_key = "twotone"
    elif rainbow:
        suit_key = "rainbow"
    else:
        suit_key = "partial"

    pair_key = "trips" if trips else "paired" if paired else "unpaired"
    texture_key = f"{high_card_rank}-high-{suit_key}-{pair_key}-{connectedness}conn"

    return BoardTexture(
        paired=paired,
        trips=trips,
        monotone=monotone,
        two_tone=two_tone,
        rainbow=rainbow,
        connectedness=connectedness,
        high_card_rank=high_card_rank,
        broadway_count=broadway_count,
        texture_key=texture_key,
    )

