
import pytest
from src.encode import Encoder

def test_encode_card():
    assert Encoder.encode_card("A♠") == [14, 0]

def test_encode_hand():
    features = Encoder.encode_hand(["A♠","K♦"], ["2♣","3♦","5♥"], 1)
    assert len(features) == 15
