# hand_evaluator.py
from typing import List, Tuple, Dict
from collections import Counter

class HandEvaluator:
    """
    Class to evaluate 5–7 card poker hands.
    Usage:
        rank, tiebreakers = HandEvaluator.evaluate_hand(cards)
    """

    RANK_STRINGS: Dict[str, int] = {
        '2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, '8': 8, '9': 9,
        '10': 10, 'J': 11, 'Q': 12, 'K': 13, 'A': 14
    }

    SUIT_STRINGS: Dict[str, str] = {
        '♠': 'Spades', '♥': 'Hearts', '♦': 'Diamonds', '♣': 'Clubs'
    }

    HAND_RANKS: Dict[str, int] = {
        "High Card": 0,
        "One Pair": 1,
        "Two Pair": 2,
        "Three of a Kind": 3,
        "Straight": 4,
        "Flush": 5,
        "Full House": 6,
        "Four of a Kind": 7,
        "Straight Flush": 8,
        "Royal Flush": 9
    }

    @classmethod
    def parse_card(cls, card: str) -> Tuple[int, str]:
        """Convert a card string like 'A♠' or '10♥' to (rank, suit)."""
        if not card or len(card) < 2:
            raise ValueError(f"Invalid card string: '{card}'")
        if len(card) == 3:  # Handle '10' cards
            rank_str = card[:2]
            suit_sym = card[2]
        else:
            rank_str = card[0]
            suit_sym = card[1]

        if rank_str not in cls.RANK_STRINGS or suit_sym not in cls.SUIT_STRINGS:
            raise ValueError(f"Invalid card string: '{card}'")

        return cls.RANK_STRINGS[rank_str], cls.SUIT_STRINGS[suit_sym]

    @classmethod
    def evaluate_hand(cls, cards: List[str]) -> Tuple[int, List[int]]:
        """Evaluate 5–7 cards and return (rank_level, tiebreakers)."""
        if len(cards) < 5:
            raise ValueError("Need at least 5 valid cards to evaluate a hand.")

        parsed = [cls.parse_card(c) for c in cards]
        ranks = [r for r, _ in parsed]
        suits = [s for _, s in parsed]

        rank_counts = Counter(ranks)
        suit_counts = Counter(suits)

        def kickers(exclude: List[int], n: int) -> List[int]:
            return sorted((r for r in ranks if r not in exclude), reverse=True)[:n]

        def find_straight(rank_list: List[int]) -> int:
            uniq = sorted(set(rank_list), reverse=True)
            if 14 in uniq:
                uniq.append(1)  # Ace low
            run = 1
            for i in range(len(uniq) - 1):
                if uniq[i] - uniq[i + 1] == 1:
                    run += 1
                    if run == 5:
                        return uniq[i - run + 1] + 4
                else:
                    run = 1
            return 0

        # Check flush
        flush_suit = next((s for s, cnt in suit_counts.items() if cnt >= 5), None)
        flush_cards = sorted([r for r, s in parsed if s == flush_suit], reverse=True) if flush_suit else []

        # Straight flush / Royal flush
        if flush_suit:
            sf_high = find_straight(flush_cards)
            if sf_high:
                if sf_high == 14:
                    return cls.HAND_RANKS["Royal Flush"], [14]
                return cls.HAND_RANKS["Straight Flush"], [sf_high]

        # Four of a kind
        four = [r for r, cnt in rank_counts.items() if cnt == 4]
        if four:
            kicker = kickers(four, 1)
            return cls.HAND_RANKS["Four of a Kind"], four + kicker

        # Full house
        threes = sorted([r for r, cnt in rank_counts.items() if cnt == 3], reverse=True)
        pairs = sorted([r for r, cnt in rank_counts.items() if cnt == 2], reverse=True)
        if threes and (len(threes) > 1 or pairs):
            first = threes[0]
            second = threes[1] if len(threes) > 1 else pairs[0]
            return cls.HAND_RANKS["Full House"], [first, second]

        # Flush
        if flush_cards:
            return cls.HAND_RANKS["Flush"], flush_cards[:5]

        # Straight
        straight_high = find_straight(ranks)
        if straight_high:
            return cls.HAND_RANKS["Straight"], [straight_high]

        # Three of a kind
        if threes:
            kick = kickers([threes[0]], 2)
            return cls.HAND_RANKS["Three of a Kind"], [threes[0]] + kick

        # Two pair
        if len(pairs) >= 2:
            top2 = pairs[:2]
            kick = kickers(top2, 1)
            return cls.HAND_RANKS["Two Pair"], top2 + kick

        # One pair
        if pairs:
            kick = kickers([pairs[0]], 3)
            return cls.HAND_RANKS["One Pair"], [pairs[0]] + kick

        # High card
        top5 = sorted(ranks, reverse=True)[:5]
        return cls.HAND_RANKS["High Card"], top5
