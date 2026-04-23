"""
Integration test: bots play full hands against each other through PokerEnv.
Verifies the opponent interface, obs shape, and that games terminate.
Does NOT use PPO models (they haven't been retrained yet for 18-dim obs).
Uses only EasyBot heuristic opponents.
"""
import pytest
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.poker_env import PokerEnv
from bots.easy_bot import EasyBot


class EasyBotOpponentForTest:
    """Test version of EasyBotOpponent (same logic as training/train_medium.py)."""

    def __init__(self):
        self._bot = EasyBot(name="easy_opponent")

    def respond(self, env) -> int:
        stage_names = {0: "preflop", 1: "flop", 2: "turn", 3: "river"}
        game_state = {
            "hands": {"easy_opponent": env.opponent_hole},
            "community_cards": [c for c in env.board if c],
            "pot": env.pot,
            "current_bet": env.current_bet,
            "chips": {"easy_opponent": env.opponent_stack},
            "betting_round": stage_names.get(env.stage, "preflop"),
            "big_blind": 20,
            "players": [
                {
                    "name": "easy_opponent",
                    "current_bet": getattr(env, "opponent_current_bet", 0),
                }
            ],
        }
        try:
            decision = self._bot.decide_action(game_state, "easy_opponent")
            action_str = decision.get("action", "fold")
        except Exception:
            action_str = "fold"

        if action_str == "fold":
            return 0
        elif action_str in ("call", "check"):
            return 1
        else:
            return 2


def test_easy_vs_easy_50_hands():
    """Run 50 hands of EasyBot vs EasyBot through PokerEnv. All must terminate."""
    opponent = EasyBotOpponentForTest()
    player_bot = EasyBot("player")

    wins = 0
    total_hands = 50

    for hand_num in range(total_hands):
        env = PokerEnv(opponent=opponent)
        obs, _ = env.reset()

        assert obs.shape == (18,), f"Hand {hand_num}: obs shape wrong: {obs.shape}"

        done = False
        steps = 0
        total_reward = 0.0

        while not done and steps < 300:
            # Player bot makes decision
            stage_map = {0: "preflop", 1: "flop", 2: "turn", 3: "river"}
            state = {
                "hole_cards": env.hole,
                "community_cards": [c for c in env.board if c],
                "pot": env.pot,
                "current_bet": env.current_bet,
                "player_stack": env.player_stack,
                "stage": stage_map.get(env.stage, "preflop"),
                "big_blind": 20,
                "player_current_bet": getattr(env, "player_current_bet", 0),
                "to_call": max(0, env.current_bet - getattr(env, "player_current_bet", 0)),
                "chips": {"player": env.player_stack},
                "hands": {"player": env.hole},
                "community_cards": [c for c in env.board if c],
                "betting_round": stage_map.get(env.stage, "preflop"),
                "players": [
                    {
                        "name": "player",
                        "current_bet": getattr(env, "player_current_bet", 0),
                    }
                ],
            }
            decision = player_bot.decide_action(state, "player")
            action_str = decision.get("action", "fold")

            if action_str == "fold":
                action = 0
            elif action_str in ("call", "check"):
                action = 1
            else:
                action = 2

            obs, reward, done, _, _ = env.step(action)
            total_reward += reward
            steps += 1

        assert done, f"Hand {hand_num} did not terminate in {steps} steps"
        if total_reward > 0:
            wins += 1

    # Just verify games ran and terminated — win rate is not meaningful in heuristic test
    assert total_hands == 50
    print(f"\nEasy vs Easy: {total_hands} hands completed, player won {wins}")


def test_env_opponent_interface_contract():
    """Verify opponent.respond() receives env with correct attributes."""
    calls = []

    class InspectingOpponent:
        def respond(self, env) -> int:
            calls.append({
                "has_hole": len(env.opponent_hole) == 2,
                "has_board": isinstance(env.board, list),
                "has_pot": env.pot > 0,
                "stage": env.stage,
                "obs_shape": env._get_opponent_obs().shape,
            })
            return 0  # always fold

    env = PokerEnv(opponent=InspectingOpponent())
    env.reset()
    env.step(2)  # raise to trigger opponent response

    assert len(calls) > 0, "Opponent.respond() was never called"
    call = calls[0]
    assert call["has_hole"], "Opponent did not receive hole cards"
    assert call["has_board"], "Opponent did not receive board"
    assert call["obs_shape"] == (18,), f"Opponent obs shape wrong: {call['obs_shape']}"


def test_stage_increases_during_hand():
    """Stages must go 0→1→2→3 in order, never backward."""
    class AlwaysCallOpponent:
        def respond(self, env):
            return 1

    env = PokerEnv(opponent=AlwaysCallOpponent())
    env.reset()

    stages_seen = [env.stage]
    done = False
    steps = 0

    while not done and steps < 100:
        obs, _, done, _, _ = env.step(1)  # always call/check
        stages_seen.append(env.stage)
        steps += 1

    for i in range(1, len(stages_seen)):
        assert stages_seen[i] >= stages_seen[i - 1], (
            f"Stage went backward: {stages_seen[i-1]} → {stages_seen[i]} at step {i}"
        )
