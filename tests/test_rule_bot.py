import pytest
from src.rule_bot import RuleBot

def test_rulebot_decide_action():
    bot = RuleBot("Alice")
    bot.hand = ["A♠", "A♦"]
    action = bot.decide_action(["2♣", "3♦", "5♥"], min_bet=5)
    assert action == "bet"
