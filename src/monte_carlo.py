# src/monte_carlo.py
from deck import Deck
from hand_evaluator import HandEvaluator
import random

class MonteCarlo:
    """
    Monte Carlo simulator for poker hand equity estimation.
    """
    def __init__(self, num_simulations=1000):
        self.num_simulations = num_simulations

    def simulate(self, hand, community, num_opponents):
        """
        Simulate outcomes and return win percentage for given hand.
        """
        wins = 0
        for _ in range(self.num_simulations):
            deck = Deck()
            # Remove known cards from deck
            for c in hand + community:
                if c in deck.cards:
                    deck.cards.remove(c)
            deck.shuffle()

            # Deal random hands to opponents
            opponents_hands = [deck.draw(2) for _ in range(num_opponents)]
            # Complete community cards if less than 5
            current_community = community.copy()
            while len(current_community) < 5:
                current_community.append(deck.draw(1))

            # Evaluate all hands
            hand_rank, _ = HandEvaluator.evaluate_hand(hand + current_community)
            opponent_ranks = [HandEvaluator.evaluate_hand(h + current_community)[0] for h in opponents_hands]

            if all(hand_rank >= r for r in opponent_ranks):
                wins += 1

        return wins / self.num_simulations
