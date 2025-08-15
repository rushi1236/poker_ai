# ============================================
# 🃏 rule_bot.py
# Simple Rule-Based Poker Bot
# ============================================

from typing import List
from engine import Engine
from hand_evaluator import HandEvaluator

# ---------------------------
# 1️⃣ RuleBot class
# ---------------------------
class RuleBot:
    """
    Simple rule-based bot:
    - Bets if hand is One Pair or better
    - Folds if only High Card
    """
    def __init__(self, name: str):
        self.name = name
        self.hand: List[str] = []
        self.stack: int = 100  # starting chips

    def decide_action(self, community_cards: List[str], min_bet: int) -> str:
        all_cards = self.hand + community_cards
        rank, tiebreaker = HandEvaluator.evaluate_hand(all_cards)
        if rank >= HandEvaluator.HAND_RANKS["One Pair"]:
            return "bet"
        return "fold"

# ---------------------------
# 2️⃣ Game simulation
# ---------------------------
def play_simple_round(player_names: List[str], min_bet: int = 5):
    engine = Engine(player_names)
    engine.deck.shuffle()
    engine.deal_hole_cards()
    engine.deal_flop()
    engine.deal_turn()
    engine.deal_river()

    print("\n--- Players' hands ---")
    for player in engine.players:
        print(f"{player.name} hand:", player.hand)

    print("\nCommunity cards:", engine.community_cards)

    print("\n--- RuleBot Actions ---")
    for player in engine.players:
        bot = RuleBot(player.name)
        bot.hand = player.hand
        action = bot.decide_action(engine.community_cards, min_bet)
        print(f"{player.name} decides to {action.upper()}")

    engine.show_table()


# ---------------------------
# 3️⃣ Run a test round
# ---------------------------
if __name__ == "__main__":
    player_names = ["Alice", "Bob", "Charlie"]
    play_simple_round(player_names)
