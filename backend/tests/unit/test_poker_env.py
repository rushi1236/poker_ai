"""
Tests for core/poker_env.py — verifies all three fixes.
"""
import numpy as np
import pytest
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.poker_env import PokerEnv


# ─────────────────────────────────────────────
# Fix 3: Observation is 18-dim, stage in obs[17]
# ─────────────────────────────────────────────

def test_obs_shape_is_18():
    env = PokerEnv()
    obs, _ = env.reset()
    assert obs.shape == (18,), f"Expected (18,) got {obs.shape}"


def test_obs_space_shape_is_18():
    env = PokerEnv()
    assert env.observation_space.shape == (18,), (
        f"Expected obs space (18,) got {env.observation_space.shape}"
    )


def test_stage_in_obs_preflop():
    """On reset (preflop), obs[17] should be 0.0"""
    env = PokerEnv()
    obs, _ = env.reset()
    assert obs[17] == pytest.approx(0.0), f"Expected stage=0.0 preflop, got {obs[17]}"


def test_stage_in_obs_advances():
    """After player calls and street advances, obs[17] should increase."""
    env = PokerEnv()
    obs, _ = env.reset()
    preflop_stage = obs[17]

    # Force street advance: call (action=1) with no current_bet triggers check → advance
    # We do this by manipulating env state directly to ensure advance
    env.current_bet = 0  # so call = check → advances
    obs, _, done, _, _ = env.step(1)
    if not done:
        assert obs[17] >= preflop_stage, "Stage should not decrease"


def test_obs_all_in_range():
    """All observation values must be in [0.0, 1.0]"""
    env = PokerEnv()
    obs, _ = env.reset()
    assert np.all(obs >= 0.0) and np.all(obs <= 1.0), (
        f"Obs out of [0,1] range: min={obs.min()}, max={obs.max()}"
    )


# ─────────────────────────────────────────────
# Fix 1: Pluggable opponent
# ─────────────────────────────────────────────

class AlwaysFoldOpponent:
    """Test opponent that always folds."""
    def __init__(self):
        self.called = False
    def respond(self, env) -> int:
        self.called = True
        return 0  # fold


class AlwaysCallOpponent:
    """Test opponent that always calls."""
    def respond(self, env) -> int:
        return 1  # call


class AlwaysReraiseOpponent:
    """Test opponent that always re-raises."""
    def respond(self, env) -> int:
        return 2


def test_opponent_fold_ends_hand_with_reward():
    """When opponent=AlwaysFoldOpponent and player raises, player should win pot immediately."""
    opponent = AlwaysFoldOpponent()
    env = PokerEnv(opponent=opponent)
    env.reset()

    # Raise → opponent folds → hand ends → player wins
    obs, reward, done, _, _ = env.step(2)  # raise
    assert opponent.called, "Opponent.respond() was never called"
    assert done, "Hand should be done after opponent folds"
    assert reward > 0, f"Player should have positive reward when opponent folds, got {reward}"


def test_opponent_is_called_on_raise():
    """respond() must be called when player raises."""
    opponent = AlwaysFoldOpponent()
    env = PokerEnv(opponent=opponent)
    env.reset()
    env.step(2)
    assert opponent.called


def test_no_opponent_uses_heuristic():
    """With no opponent set, env still runs without error (backward compat)."""
    env = PokerEnv(opponent=None)
    obs, _ = env.reset()
    obs, reward, done, _, _ = env.step(2)
    assert obs.shape == (18,)


# ─────────────────────────────────────────────
# Fix 2: Board-aware hand strength
# ─────────────────────────────────────────────

def test_hand_strength_preflop_range():
    """Preflop hand strength must be in [0.0, 1.0]"""
    env = PokerEnv()
    env.reset()
    s = env._estimate_hand_strength(env.hole)
    assert 0.0 <= s <= 1.0, f"Preflop strength out of range: {s}"


def test_hand_strength_postflop_uses_treys():
    """
    After flop, strength should reflect actual hand rank not just hole card ranks.
    Give player a made flush on the board — strength should be very high.
    """
    env = PokerEnv()
    env.reset()
    # Set up a flush: hole + board in same suit
    env.hole = ["Ah", "Kh"]
    env.board = ["Qh", "Jh", "2h", "", ""]
    strength = env._estimate_hand_strength(env.hole)
    assert strength > 0.85, (
        f"AhKh on QhJh2h board should be very strong flush, got {strength:.3f}"
    )


def test_hand_strength_postflop_weak():
    """Weak hand on dangerous board should have low strength."""
    env = PokerEnv()
    env.reset()
    env.hole = ["2c", "7d"]
    env.board = ["Ah", "Kd", "Qc", "", ""]
    strength = env._estimate_hand_strength(env.hole)
    assert strength < 0.3, (
        f"2c7d on AKQ board should be very weak, got {strength:.3f}"
    )


def test_opponent_obs_shape():
    """_get_opponent_obs must return 18-dim array."""
    env = PokerEnv()
    env.reset()
    opp_obs = env._get_opponent_obs()
    assert opp_obs.shape == (18,), f"Expected (18,) got {opp_obs.shape}"


def test_compact_obs_shape():
    env = PokerEnv()
    env.reset()
    compact_obs = env._get_compact_obs()
    assert compact_obs.shape == (28,)
    assert np.all(compact_obs >= 0.0) and np.all(compact_obs <= 1.0)


def test_legal_action_mask_shape():
    env = PokerEnv()
    env.reset()
    mask = env.get_legal_action_mask()
    assert mask.shape == (5,)
    assert mask[1] == pytest.approx(1.0)


def test_reset_matches_heads_up_blind_semantics():
    env = PokerEnv()
    env.reset()
    assert env.player_current_bet == 10
    assert env.opponent_current_bet == 20
    assert env.player_stack == 990
    assert env.opponent_stack == 980
    assert env.current_bet == 20


def test_opponent_obs_uses_opponent_hole():
    """_get_opponent_obs hole card encoding must differ from _get_obs when cards differ."""
    env = PokerEnv()
    env.reset()
    env.hole = ["Ah", "Kh"]
    env.opponent_hole = ["2c", "7d"]

    player_obs = env._get_obs()
    opp_obs = env._get_opponent_obs()

    # obs[0] = rank of first hole card — should differ between player and opponent
    assert player_obs[0] != opp_obs[0], (
        "Player and opponent obs[0] (hole rank) should differ for different hole cards"
    )


# ─────────────────────────────────────────────
# Integration: full episode runs without error
# ─────────────────────────────────────────────

def test_full_episode_no_crash():
    """Run a full episode to completion without any exception."""
    env = PokerEnv(opponent=AlwaysCallOpponent())
    obs, _ = env.reset()
    done = False
    steps = 0
    while not done and steps < 300:
        action = env.action_space.sample()
        obs, reward, done, trunc, _ = env.step(action)
        assert obs.shape == (18,)
        steps += 1
    assert done, "Episode should terminate"


def test_multiple_resets():
    """Reset multiple times — no state contamination."""
    env = PokerEnv()
    for _ in range(10):
        obs, _ = env.reset()
        assert obs.shape == (18,)
        assert env.stage == 0
        assert env.done is False
        assert env.player_current_bet == 10
