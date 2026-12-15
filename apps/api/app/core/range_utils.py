from __future__ import annotations

from typing import Set

from app.core.board_generator import RANK_VALUE


def expand_range_hand_classes(range_text: str) -> Set[str]:
    classes: set[str] = set()
    for raw_token in range_text.split(","):
        token = raw_token.strip()
        if not token:
            continue
        token = token.split(":", 1)[0]
        if len(token) == 2 and token[0] == token[1]:
            classes.add(token)
        elif len(token) == 2:
            ranks = _ordered_ranks(token[0], token[1])
            classes.add(ranks + "s")
            classes.add(ranks + "o")
        elif len(token) == 3 and token[2] in {"s", "o"}:
            classes.add(_ordered_ranks(token[0], token[1]) + token[2])
    return classes


def hand_class(cards: list[str]) -> str:
    if len(cards) != 2:
        raise ValueError("Hand class requires exactly two cards.")
    left, right = cards
    if left[0] == right[0]:
        return left[0] + right[0]
    return _ordered_ranks(left[0], right[0]) + ("s" if left[1] == right[1] else "o")


def hand_in_range(cards: list[str], range_text: str) -> bool:
    return hand_class(cards) in expand_range_hand_classes(range_text)


def _ordered_ranks(left: str, right: str) -> str:
    return "".join(sorted([left, right], key=lambda rank: RANK_VALUE[rank], reverse=True))
