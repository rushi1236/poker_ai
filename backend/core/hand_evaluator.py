from __future__ import annotations

from typing import Iterable, List, Tuple

try:
    from treys import Card, Evaluator
except ImportError:
    from backend.treys import Card, Evaluator


_EVALUATOR = Evaluator()
_UNICODE_SUIT_MAP = {
    "♠": "s",
    "♣": "c",
    "♥": "h",
    "♦": "d",
}
_RANK_STRENGTH = {
    "Royal Flush": 10,
    "Straight Flush": 9,
    "Four of a Kind": 8,
    "Full House": 7,
    "Flush": 6,
    "Straight": 5,
    "Three of a Kind": 4,
    "Two Pair": 3,
    "Pair": 2,
    "High Card": 1,
}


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
    if not suit:
        raise ValueError(f"Invalid card: {card!r}")
    return f"{rank}{suit}"


def _to_treys_cards(cards: Iterable[str]) -> List[int]:
    return [Card.new(_normalize_card(card)) for card in cards if card]


def evaluate_raw_score(hole: List[str], community: List[str]) -> int:
    board = _to_treys_cards(community or [])
    hand = _to_treys_cards(hole or [])
    if len(hand) < 2:
        raise ValueError("Two hole cards are required to evaluate a hand")
    return _EVALUATOR.evaluate(board, hand)


def evaluate_hand(hole: List[str], community: List[str]) -> Tuple[int, int]:
    score = evaluate_raw_score(hole, community)
    return (-score, 0)


def compare_hands(hole_a: List[str], hole_b: List[str], community: List[str]) -> int:
    score_a = evaluate_raw_score(hole_a, community)
    score_b = evaluate_raw_score(hole_b, community)
    if score_a < score_b:
        return 1
    if score_a > score_b:
        return -1
    return 0


def hand_rank_name(hole: List[str], community: List[str]) -> str:
    score = evaluate_raw_score(hole, community)
    return _EVALUATOR.class_to_string(_EVALUATOR.get_rank_class(score))


def rank_to_strength(hand_rank: str) -> int:
    return _RANK_STRENGTH.get(hand_rank, 1)
