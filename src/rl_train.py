
"""
Training helper exposing `train_rl_bot(episodes, save_path)`.

This is intentionally small and deterministic for tests:
 - plays two-player hands (RL vs RuleBot)
 - computes a simple reward: +1 win, 0 tie, -1 loss
 - calls rl.observe(..., done=True) after each hand
 - saves q-table to save_path and returns the trained RLBot
"""

from __future__ import annotations
import os
import random
from typing import Optional

try:
    from rl_bot import RLBot
    from rule_bot import RuleBot
    from engine import Engine
    from hand_evaluator import HandEvaluator
except Exception:
    from .rl_bot import RLBot  
    from .rule_bot import RuleBot  
    from .engine import Engine  
    from .hand_evaluator import HandEvaluator  


def _compare_hands(hand1, hand2, community):
    r1, t1 = HandEvaluator.evaluate_hand(hand1 + community)
    r2, t2 = HandEvaluator.evaluate_hand(hand2 + community)
    if r1 > r2:
        return 1
    if r2 > r1:
        return -1
    if t1 > t2:
        return 1
    if t2 > t1:
        return -1
    return 0


def play_one_hand(rl: RLBot, opponent: RuleBot) -> float:
    """
    Play a single full-deal hand and return reward for RL: +1 win, 0 tie, -1 loss.
    """
    engine = Engine(["RL", "OPP"])
    engine.deck.shuffle()
    engine.deal_hole_cards()
    engine.deal_flop()
    engine.deal_turn()
    engine.deal_river()

    community = getattr(engine, "community_cards", None)
    if community is None:
        community = getattr(engine, "board", [])

    rl.hand = engine.players[0].hand
    opponent.hand = engine.players[1].hand

    rl.decide_action(community, num_opponents=1)
    try:
        opponent.decide_action(community, min_bet=5)
    except TypeError:
        pass
    
    cmp = _compare_hands(rl.hand, opponent.hand, community)
    if cmp == 1:
        reward = 1.0
    elif cmp == -1:
        reward = -1.0
    else:
        reward = 0.0

    rl.observe(reward=reward, next_community_cards=community, num_opponents=1, done=True)
    return reward


def train_rl_bot(episodes: int = 100, save_path: Optional[str] = "rl_qtable.pkl", seed: Optional[int] = 42) -> RLBot:
    """
    Train RLBot vs RuleBot for `episodes` hands, save Q-table to save_path, and return the trained bot.
    Intended for quick smoke tests (use small episode counts in CI).
    """
    random.seed(seed)
    rl = RLBot(epsilon=0.2, alpha=0.2, gamma=0.95, seed=seed)
    opponent = RuleBot("RuleOpp")
    for ep in range(episodes):
        _ = play_one_hand(rl, opponent)

    if save_path:
        folder = os.path.dirname(save_path)
        if folder and not os.path.exists(folder):
            os.makedirs(folder, exist_ok=True)
        rl.save(save_path)
    return rl

if __name__ == "__main__":
    trained = train_rl_bot(episodes=200, save_path="rl_qtable.pkl")
    print("Training finished, sample q_table size:", len(trained.q_table))
