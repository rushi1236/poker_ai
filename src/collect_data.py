from engine import Engine
from rule_bot import RuleBot
from typing import List, Dict
import csv

class DataCollector:
    def __init__(self, player_names: List[str], num_games: int = 1000):
        self.player_names = player_names
        self.num_games = num_games
        self.data: List[Dict] = []

    def simulate_game(self):
        engine = Engine(self.player_names)
        engine.deck.shuffle()
        engine.deal_hole_cards()
        engine.deal_flop()
        engine.deal_turn()
        engine.deal_river()
        community = engine.community_cards
        num_opponents = len(engine.players) - 1

        for player in engine.players:
            bot = RuleBot(player.name)
            bot.hand = player.hand
            action = bot.decide_action(community, min_bet=5)
            row = {
                # Ensure hand & community are **lists of strings**
                "hand": list(player.hand),
                "community": list(community),
                "num_opponents": num_opponents,
                "action": action
            }
            self.data.append(row)

    def generate_dataset(self):
        for _ in range(self.num_games):
            self.simulate_game()
        return self.data

    def save_csv(self, filename="dataset.csv"):
        if not self.data:
            raise ValueError("No data to save. Run generate_dataset() first.")
        keys = self.data[0].keys()
        with open(filename, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=keys)
            writer.writeheader()
            writer.writerows(self.data)
