import pytest
from src.deck import Deck

def test_deck_length():
    deck = Deck()
    assert len(deck) == 52

def test_draw_card():
    deck = Deck()
    card = deck.draw()
    assert isinstance(card, str)
    assert len(deck) == 51

