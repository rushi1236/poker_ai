import pytest
from src.hand_evaluator import HandEvaluator

def test_high_card():
    cards = ["2♠", "5♥", "7♦", "9♣", "J♠"]
    rank, tiebreakers = HandEvaluator.evaluate_hand(cards)
    assert rank == HandEvaluator.HAND_RANKS["High Card"]
