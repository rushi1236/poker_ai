import pytest
from src.utils import flatten, pad_cards

def test_flatten():
    nested = [[1,2],[3,4]]
    flat = flatten(nested)
    assert flat == [1,2,3,4]

def test_pad_cards():
    cards = ["A♠","K♦"]
    padded = pad_cards(cards.copy(), total=5)
    assert len(padded) == 5
