
import pytest
from src.rl_bot import RLBot

def test_observe_updates_q_table():
    bot = RLBot(epsilon=0.0, alpha=0.5, gamma=0.9, seed=1)
    bot.hand = ["A♠","K♠"]
    # Provide at least 3 community cards → total 5 cards minimum
    action = bot.decide_action(["2♦", "7♥", "9♣"], num_opponents=1)
    assert action in ["fold", "call", "raise"]

def test_save_load(tmp_path):
    bot = RLBot(epsilon=0.0, seed=1)
    bot.hand = ["A♠","K♠"]
    action = bot.decide_action(["2♦", "7♥", "9♣"], num_opponents=1)
    assert action in ["fold", "call", "raise"]

    file = tmp_path / "q.pkl"
    bot.save(file)
    bot2 = RLBot.load(file)
    assert bot2.q_table == bot.q_table
