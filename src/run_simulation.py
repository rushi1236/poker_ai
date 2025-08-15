# src/run_simulations.py
from engine import Engine
from rule_bot import RuleBot

class Simulator:
    def __init__(self, player_names, num_games=100):
        self.player_names = player_names
        self.num_games = num_games

    def run(self):
        results = []
        for _ in range(self.num_games):
            engine = Engine(self.player_names)
            engine.deck.shuffle()
            engine.deal_hole_cards()
            engine.deal_flop()
            engine.deal_turn()
            engine.deal_river()
            game_result = {p.name:p.hand for p in engine.players}
            results.append(game_result)
        return results
