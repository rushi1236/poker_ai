from __future__ import annotations

from collections import Counter
from itertools import combinations
from typing import Iterable, List, Sequence, Tuple


RANKS = "23456789TJQKA"
SUITS = {"s", "h", "d", "c"}
_UNICODE_SUIT_MAP = {
    "♠": "s",
    "♣": "c",
    "♥": "h",
    "♦": "d",
}
_BASE = 15 ** 5


def _normalize_card(card: str) -> str:
    card = (card or "").strip()
    if not card:
        raise ValueError("Card value is required")

    if card.startswith("10"):
        rank = "T"
        suit = card[2:]
    else:
        rank = card[0].upper()
        suit = card[1:]

    suit = _UNICODE_SUIT_MAP.get(suit, suit.lower())
    if rank not in RANKS or suit not in SUITS:
        raise ValueError(f"Invalid card: {card!r}")
    return f"{rank}{suit}"


class Card:
    @staticmethod
    def new(card: str) -> str:
        return _normalize_card(card)


class Evaluator:
    _CLASS_TO_STRING = {
        1: "Royal Flush",
        2: "Straight Flush",
        3: "Four of a Kind",
        4: "Full House",
        5: "Flush",
        6: "Straight",
        7: "Three of a Kind",
        8: "Two Pair",
        9: "Pair",
        10: "High Card",
    }

    def __init__(self):
        self._score_to_class: dict[int, int] = {}

    def evaluate(self, board: Sequence[str], hand: Sequence[str]) -> int:
        cards = [Card.new(card) for card in list(board) + list(hand)]
        if len(cards) < 5:
            raise ValueError("Need at least five total cards to evaluate")

        best_key = None
        best_class = None
        for combo in combinations(cards, 5):
            category, tiebreaker, class_id = _score_five_card_hand(combo)
            key = (category, tiebreaker)
            if best_key is None or key > best_key:
                best_key = key
                best_class = class_id

        assert best_key is not None and best_class is not None
        category, tiebreaker = best_key
        encoded = _encode_tiebreaker(tiebreaker)
        score = (9 - category) * _BASE + ((_BASE - 1) - encoded)
        self._score_to_class[score] = best_class
        return score

    def get_rank_class(self, score: int) -> int:
        return self._score_to_class.get(score, 10)

    def class_to_string(self, class_id: int) -> str:
        return self._CLASS_TO_STRING.get(class_id, "High Card")


def _parse_cards(cards: Iterable[str]) -> List[Tuple[int, str]]:
    parsed = []
    for card in cards:
        normalized = Card.new(card)
        parsed.append((RANKS.index(normalized[0]) + 2, normalized[1]))
    return parsed


def _straight_high(ranks: Sequence[int]) -> int | None:
    unique = sorted(set(ranks), reverse=True)
    if 14 in unique:
        unique.append(1)

    run = 1
    for index in range(1, len(unique)):
        if unique[index] == unique[index - 1] - 1:
            run += 1
            if run >= 5:
                return unique[index - 4]
        else:
            run = 1
    return None


def _score_five_card_hand(cards: Sequence[str]) -> Tuple[int, Tuple[int, ...], int]:
    parsed = _parse_cards(cards)
    ranks = sorted((rank for rank, _ in parsed), reverse=True)
    suits = [suit for _, suit in parsed]
    counts = Counter(ranks)
    rank_groups = sorted(counts.items(), key=lambda item: (item[1], item[0]), reverse=True)

    is_flush = len(set(suits)) == 1
    straight_high = _straight_high(ranks)

    if is_flush and straight_high:
        if straight_high == 14 and set(ranks) == {10, 11, 12, 13, 14}:
            return 9, (14,), 1
        return 8, (straight_high,), 2

    if rank_groups[0][1] == 4:
        quad = rank_groups[0][0]
        kicker = max(rank for rank in ranks if rank != quad)
        return 7, (quad, kicker), 3

    if rank_groups[0][1] == 3 and rank_groups[1][1] == 2:
        return 6, (rank_groups[0][0], rank_groups[1][0]), 4

    if is_flush:
        return 5, tuple(ranks), 5

    if straight_high:
        return 4, (straight_high,), 6

    if rank_groups[0][1] == 3:
        trip = rank_groups[0][0]
        kickers = tuple(rank for rank in ranks if rank != trip)
        return 3, (trip,) + kickers, 7

    if rank_groups[0][1] == 2 and rank_groups[1][1] == 2:
        high_pair = max(rank_groups[0][0], rank_groups[1][0])
        low_pair = min(rank_groups[0][0], rank_groups[1][0])
        kicker = max(rank for rank in ranks if rank not in {high_pair, low_pair})
        return 2, (high_pair, low_pair, kicker), 8

    if rank_groups[0][1] == 2:
        pair = rank_groups[0][0]
        kickers = tuple(rank for rank in ranks if rank != pair)
        return 1, (pair,) + kickers, 9

    return 0, tuple(ranks), 10


def _encode_tiebreaker(values: Sequence[int]) -> int:
    padded = list(values)[:5] + [0] * (5 - len(values))
    encoded = 0
    for value in padded:
        encoded = (encoded * 15) + int(value)
    return encoded
