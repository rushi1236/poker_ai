
"""
Tabular Q-learning RLBot.

- decide_action(community_cards, num_opponents) -> "fold" | "bet"
- observe(reward, next_community_cards, num_opponents, done)
- save(path) and classmethod load(path) -> RLBot instance
"""

from __future__ import annotations
import os
import pickle
import random
from typing import Dict, Tuple, List, Optional

try:
    from hand_evaluator import HandEvaluator
except Exception:
  
    from .hand_evaluator import HandEvaluator 

class RLBot:
    ACTIONS = ["fold", "bet"]

    def __init__(
        self,
        name: str = "RLBot",
        epsilon: float = 0.1,
        alpha: float = 0.3,
        gamma: float = 0.95,
        q_init: float = 0.0,
        seed: Optional[int] = None,
    ) -> None:
        self.name = name
        self.hand: List[str] = []

        # RL hyperparams
        self.epsilon = float(epsilon)
        self.alpha = float(alpha)
        self.gamma = float(gamma)
        self.q_init = float(q_init)

        self._rng = random.Random(seed)

        # q_table: key -> [q_for_fold, q_for_bet]
        self.q_table: Dict[Tuple[int, int, int], List[float]] = {}

        # cached transition for single-step update
        self._last_state: Optional[Tuple[int, int, int]] = None
        self._last_action: Optional[int] = None

    def decide_action(self, community_cards: List[str], num_opponents: int) -> str:
        """
        Epsilon-greedy over two actions. The Engine must set self.hand first.
        """
        state = self._discretize_state(self.hand, community_cards, num_opponents)
        q_vals = self.q_table.setdefault(state, [self.q_init] * len(self.ACTIONS))

        if self._rng.random() < self.epsilon:
            action_idx = self._rng.randrange(len(self.ACTIONS))
        else:
            max_q = max(q_vals)
            action_idx = q_vals.index(max_q)  

        self._last_state = state
        self._last_action = action_idx
        return self.ACTIONS[action_idx]

    
    def observe(
        self,
        reward: float,
        next_community_cards: List[str],
        num_opponents: int,
        done: bool,
    ) -> None:
        """
        Q-learning update from cached (s,a) to observed reward and next state.
        If done==True, use target = reward (no bootstrap).
        """
        if self._last_state is None or self._last_action is None:
            return

        s = self._last_state
        a = self._last_action
        q_sa = self.q_table.setdefault(s, [self.q_init] * len(self.ACTIONS))[a]

        if done:
            target = reward
        else:
            s_next = self._discretize_state(self.hand, next_community_cards, num_opponents)
            q_next = self.q_table.setdefault(s_next, [self.q_init] * len(self.ACTIONS))
            target = reward + self.gamma * max(q_next)

        self.q_table[s][a] = q_sa + self.alpha * (target - q_sa)

        if done:
            # reset cached transition at end of episode
            self._last_state = None
            self._last_action = None

    def save(self, path: str) -> None:
        payload = dict(
            q_table=self.q_table,
            epsilon=self.epsilon,
            alpha=self.alpha,
            gamma=self.gamma,
            q_init=self.q_init,
            name=self.name,
        )
        with open(path, "wb") as f:
            pickle.dump(payload, f)

    @classmethod
    def load(cls, path: str) -> "RLBot":
        """Load saved RLBot payload and return an RLBot instance."""
        if not os.path.exists(path):
            raise FileNotFoundError(f"No such file: {path}")
        with open(path, "rb") as f:
            payload = pickle.load(f)

        bot = cls(
            name=payload.get("name", "RLBot"),
            epsilon=float(payload.get("epsilon", 0.1)),
            alpha=float(payload.get("alpha", 0.3)),
            gamma=float(payload.get("gamma", 0.95)),
            q_init=float(payload.get("q_init", 0.0)),
        )
        bot.q_table = payload.get("q_table", {})
        return bot

    def _discretize_state(self, hand: List[str], community_cards: List[str], num_opponents: int):
        street = self._street_from_community(community_cards)
        strength = self._strength_bucket(hand, community_cards)
        opp_bucket = min(max(int(num_opponents), 0), 5)
        return (street, strength, opp_bucket)

    @staticmethod
    def _street_from_community(community_cards: List[str]) -> int:
        n = len(community_cards)
        if n <= 0:
            return 0
        if n == 3:
            return 1
        if n == 4:
            return 2
        return 3

    @staticmethod
    def _strength_bucket(hand: List[str], community_cards: List[str]) -> int:
        """
        Use HandEvaluator to compute hand rank (0..9). HandEvaluator requires
        at least 5 cards (hand + community). This method assumes caller
        provides enough cards; tests should pass 3 community cards (flop) at least.
        """
        cards = hand + community_cards
        if len(cards) < 5:
            # defensive fallback: treat as weakest if not enough cards
            return 0
        rank, _ = HandEvaluator.evaluate_hand(cards)
        return int(rank)

if __name__ == "__main__":
    bot = RLBot(epsilon=0.0, seed=42)
    bot.hand = ["A♠", "K♠"]
    action = bot.decide_action(["2♦", "7♠", "9♥"], num_opponents=1)
    print("Sample action:", action)
