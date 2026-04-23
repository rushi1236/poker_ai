"""
Tests for bots/ — verifies obs encoding is 18-dim and consistent with PokerEnv.
"""
import numpy as np
import pytest
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from bots.base_bot import BaseBot, RANKS, SUITS
from bots.easy_bot import EasyBot
from core.poker_env import PokerEnv


# ─────────────────────────────────────────────
# Fix 6: 18-dim observation in base_bot
# ─────────────────────────────────────────────

def _make_state(stage="preflop", community=None):
    return {
        "hole_cards": ["Ah", "Kd"],
        "community_cards": community or [],
        "pot": 100,
        "current_bet": 20,
        "player_stack": 900,
        "stage": stage,
        "big_blind": 20,
        "player_current_bet": 0,
        "to_call": 20,
    }


def test_encode_obs_shape_is_18():
    bot = EasyBot("test")
    state = _make_state()
    obs = bot._encode_observation(state)
    assert obs.shape == (18,), f"Expected (18,) got {obs.shape}"


def test_encode_obs_preflop_stage_is_zero():
    bot = EasyBot("test")
    state = _make_state(stage="preflop")
    obs = bot._encode_observation(state)
    assert obs[17] == pytest.approx(0.0), f"Preflop stage should be 0.0, got {obs[17]}"


def test_encode_obs_flop_stage():
    bot = EasyBot("test")
    state = _make_state(stage="flop", community=["2c", "3d", "4h"])
    obs = bot._encode_observation(state)
    expected = 1 / 3.0
    assert obs[17] == pytest.approx(expected, abs=0.01), (
        f"Flop stage should be ~{expected:.3f}, got {obs[17]}"
    )


def test_encode_obs_river_stage():
    bot = EasyBot("test")
    state = _make_state(stage="river", community=["2c", "3d", "4h", "5s", "6c"])
    obs = bot._encode_observation(state)
    assert obs[17] == pytest.approx(1.0, abs=0.01), (
        f"River stage should be 1.0, got {obs[17]}"
    )


def test_encode_obs_all_in_range():
    bot = EasyBot("test")
    state = _make_state(stage="flop", community=["Ac", "Kd", "Qh"])
    obs = bot._encode_observation(state)
    assert np.all(obs >= 0.0) and np.all(obs <= 1.0)


# ─────────────────────────────────────────────
# Consistency: PokerEnv._get_obs vs BaseBot._encode_observation
# ─────────────────────────────────────────────

def test_env_and_bot_obs_encoding_consistent():
    """
    PokerEnv._get_obs() and BaseBot._encode_observation() must produce
    identical values for the same game state.
    This test is the CRITICAL sync check.
    """
    env = PokerEnv()
    obs_env, _ = env.reset()

    bot = EasyBot("test")
    stage_map = {0: "preflop", 1: "flop", 2: "turn", 3: "river"}
    state = {
        "hole_cards": env.hole,
        "community_cards": [c for c in env.board if c],
        "pot": env.pot,
        "current_bet": env.current_bet,
        "player_stack": env.player_stack,
        "stage": stage_map[env.stage],
        "big_blind": 20,
        "player_current_bet": 0,
        "to_call": env.current_bet,
    }
    obs_bot = bot._encode_observation(state)

    np.testing.assert_array_almost_equal(
        obs_env, obs_bot, decimal=4,
        err_msg="PokerEnv._get_obs() and BaseBot._encode_observation() are out of sync"
    )


# ─────────────────────────────────────────────
# EasyBot behaviour sanity
# ─────────────────────────────────────────────

def test_easy_bot_folds_weak_hand():
    """EasyBot should fold a very weak hand facing a large bet."""
    bot = EasyBot("easy")
    game_state = {
        "hands": {"easy": ["2c", "7d"]},
        "community_cards": [],
        "pot": 500,
        "current_bet": 400,
        "chips": {"easy": 600},
        "betting_round": "preflop",
        "big_blind": 20,
        "players": [{"name": "easy", "current_bet": 0}],
    }
    # Run 10 times to handle randomness — should fold most times
    folds = sum(
        1 for _ in range(10)
        if bot.decide_action(game_state, "easy")["action"] == "fold"
    )
    assert folds >= 7, f"EasyBot should fold weak hand to huge bet most of the time, folded {folds}/10"


def test_easy_bot_does_not_crash_any_street():
    """EasyBot must not raise an exception on any betting street."""
    bot = EasyBot("easy")
    for street, community in [
        ("preflop", []),
        ("flop", ["Ac", "Kd", "Qh"]),
        ("turn", ["Ac", "Kd", "Qh", "Jc"]),
        ("river", ["Ac", "Kd", "Qh", "Jc", "Td"]),
    ]:
        game_state = {
            "hands": {"easy": ["Ah", "As"]},
            "community_cards": community,
            "pot": 100,
            "current_bet": 20,
            "chips": {"easy": 800},
            "betting_round": street,
            "big_blind": 20,
            "players": [{"name": "easy", "current_bet": 0}],
        }
        decision = bot.decide_action(game_state, "easy")
        assert "action" in decision
        assert decision["action"] in ("fold", "call", "check", "raise")
