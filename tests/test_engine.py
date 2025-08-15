import pytest
from src.engine import Engine

def test_deal_hole_cards():
    engine = Engine(["Alice", "Bob"])
    engine.deal_hole_cards()
    for player in engine.players:
        assert len(player.hand) == 2

def test_community_cards():
    engine = Engine(["Alice", "Bob"])
    engine.deal_flop()
    assert len(engine.community_cards) == 3
    engine.deal_turn()
    assert len(engine.community_cards) == 4
    engine.deal_river()
    assert len(engine.community_cards) == 5
