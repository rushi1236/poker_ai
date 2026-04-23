"""
env.py — PokerEnv (Heads-Up Texas Hold'em)
Built: Level 1, Session 1
Location: /home/rushi/yc/rl/nbooks/env.py

Observation: Box(17,) normalized to [0, 1]
  [0:4]   hole cards (rank, suit × 2)
  [4:14]  community cards (rank, suit × 5)
  [14]    pot / 2000
  [15]    current_bet / 500
  [16]    player_stack / 1000

Action: Discrete(3)
  0 = fold
  1 = call
  2 = raise

Reward: dense shaping (scaled × 0.01)
  fold:     -20 to -78  (hand strength + invested chips)
  call:     -15 to +40  (pot odds vs equity)
  raise:     -5 to +45  (hand strength)
  showdown: ±pot*0.9 or -invested*0.7
"""

import gymnasium as gym
from gymnasium import spaces
import numpy as np
from typing import Dict, Tuple, Any

RANKS = list("23456789TJQKA")
SUITS = list("cdhs")
REWARD_SCALE = 0.01


class PokerEnv(gym.Env):
    metadata = {'render_modes': ['human']}

    def __init__(self):
        super().__init__()

        self.observation_space = spaces.Box(
            low=0.0, high=1.0, shape=(17,), dtype=np.float32)
        self.action_space = spaces.Discrete(3)

        # game state
        self.deck = []
        self.hole = []
        self.opp_hole = []
        self.board = [""] * 5
        self.pot = 0
        self.player_stack = 0
        self.opp_stack = 0
        self.curr_bet = 0
        self.player_invested = 0
        self.done = False
        self.stage = 0

        self.starting_stack = 1000
        self.actions_taken = 0
        self.max_actions = 200

        self.np_random = np.random.RandomState()

    # ----------------------------------------------------------------
    # Gymnasium API
    # ----------------------------------------------------------------

    def reset(self, seed=None, options=None):
        """Reset to start of new hand. Returns (obs, info)."""
        super().reset(seed=seed)

        self.deck = [r + s for r in RANKS for s in SUITS]
        self.np_random.shuffle(self.deck)

        self.hole     = [self.deck.pop(), self.deck.pop()]
        self.opp_hole = [self.deck.pop(), self.deck.pop()]
        self.board    = [""] * 5

        # post blinds: SB=10, BB=20
        self.pot             = 30
        self.player_stack    = 980
        self.opp_stack       = 990
        self.curr_bet        = 20
        self.player_invested = 10   # SB posted

        self.stage         = 0
        self.done          = False
        self.actions_taken = 0

        return self._get_obs(), {}

    def step(self, action):
        """Execute one timestep. Returns (obs, reward, terminated, truncated, info)."""
        if self.done:
            return self._get_obs(), 0.0, True, False, {}

        self.actions_taken += 1
        reward    = 0.0
        truncated = False

        # --- player action ---
        if action == 0:    # fold
            reward    = self._fold_reward()
            self.done = True

        elif action == 1:  # call
            call_amt              = min(self.curr_bet, self.player_stack)
            self.player_stack    -= call_amt
            self.pot             += call_amt
            self.player_invested += call_amt
            reward                = self._call_reward(call_amt)
            self._advance_street()

        elif action == 2:  # raise
            raise_amt             = min(self.curr_bet * 2, self.player_stack)
            self.player_stack    -= raise_amt
            self.pot             += raise_amt
            self.player_invested += raise_amt
            self.curr_bet         = raise_amt
            reward                = self._raise_reward(raise_amt)

            opp_action = self._opponent_response(raise_amt)
            if opp_action == 0:                         # opp folds
                reward   += self.pot * 0.9
                self.done = True
            elif opp_action == 1:                       # opp calls
                opp_call        = min(raise_amt, self.opp_stack)
                self.opp_stack -= opp_call
                self.pot       += opp_call
                self._advance_street()
            else:                                       # opp re-raises
                reraise         = min(raise_amt * 2, self.opp_stack)
                self.opp_stack -= reraise
                self.pot       += reraise
                self.curr_bet   = reraise

        # --- terminal checks ---
        if self.stage >= 4:
            self.done  = True
            reward    += self._showdown_reward()

        if self.player_stack <= 0 or self.opp_stack <= 0:
            self.done  = True
            reward    += self._showdown_reward()

        if self.actions_taken >= self.max_actions:
            self.done  = True
            truncated  = True

        return self._get_obs(), float(reward * REWARD_SCALE), bool(self.done), truncated, {}

    # ----------------------------------------------------------------
    # Street advancement
    # ----------------------------------------------------------------

    def _advance_street(self):
        """
        stage 0 → 1 : deal flop  (3 cards)
        stage 1 → 2 : deal turn  (1 card)
        stage 2 → 3 : deal river (1 card)
        stage 3 → 4 : showdown
        """
        if self.stage == 0:
            self.board[0] = self.deck.pop()
            self.board[1] = self.deck.pop()
            self.board[2] = self.deck.pop()
        elif self.stage == 1:
            self.board[3] = self.deck.pop()
        elif self.stage == 2:
            self.board[4] = self.deck.pop()

        self.stage   += 1
        self.curr_bet = 0   # reset bet for new street

    # ----------------------------------------------------------------
    # Observation
    # ----------------------------------------------------------------

    def _get_obs(self) -> np.ndarray:
        obs = np.zeros(17, dtype=np.float32)

        if len(self.hole) >= 2:
            obs[0] = RANKS.index(self.hole[0][0]) / 12.0
            obs[1] = SUITS.index(self.hole[0][1]) / 3.0
            obs[2] = RANKS.index(self.hole[1][0]) / 12.0
            obs[3] = SUITS.index(self.hole[1][1]) / 3.0

        board_cards = [c for c in self.board if c]
        for i, card in enumerate(board_cards):
            obs[4 + i] = RANKS.index(card[0]) / 12.0
            obs[9 + i] = SUITS.index(card[1]) / 3.0

        obs[14] = np.clip(self.pot          / 2000.0, 0.0, 1.0)
        obs[15] = np.clip(self.curr_bet     / 500.0,  0.0, 1.0)
        obs[16] = np.clip(self.player_stack / 1000.0, 0.0, 1.0)

        return obs

    # ----------------------------------------------------------------
    # Reward functions  (REWARD_SCALE applied once in step())
    # ----------------------------------------------------------------

    def _fold_reward(self) -> float:
        strength = self._estimate_hand_strength(self.hole)
        penalty  = -20.0
        if strength > 0.7:    penalty -= 50.0
        elif strength > 0.5:  penalty -= 25.0
        penalty -= self.player_invested * 0.4
        return float(penalty)

    def _call_reward(self, call_amt: int) -> float:
        strength = self._estimate_hand_strength(self.hole)
        denom    = self.pot + call_amt
        pot_odds = call_amt / denom if denom > 0 else 0.0
        if strength > pot_odds + 0.15:
            return float(10 + (strength - pot_odds) * 30.0)
        elif strength > pot_odds:
            return 5.0
        else:
            return float(-15 - (pot_odds - strength) * 20.0)

    def _raise_reward(self, raise_amt: int) -> float:
        strength = self._estimate_hand_strength(self.hole)
        if strength > 0.7:    return float(20 + strength * 25.0)
        elif strength > 0.45: return 8.0
        else:                 return -5.0

    def _showdown_reward(self) -> float:
        strength     = self._estimate_hand_strength(self.hole)
        opp_strength = self._estimate_hand_strength(self.opp_hole)
        if strength > opp_strength:
            return float(self.pot * 0.9)
        elif strength < opp_strength:
            return float(-self.player_invested * 0.7)
        else:
            return -10.0

    # ----------------------------------------------------------------
    # Opponent model
    # ----------------------------------------------------------------

    def _opponent_response(self, raise_amt: int) -> int:
        """Returns 0=fold, 1=call, 2=reraise"""
        strength = self._estimate_hand_strength(self.opp_hole)
        if self.np_random.random() < 0.05:                          return 0
        if strength > 0.65 and self.np_random.random() < 0.4:      return 2
        return 1

    # ----------------------------------------------------------------
    # Hand strength heuristic
    # ----------------------------------------------------------------

    def _estimate_hand_strength(self, hole) -> float:
        if not hole or len(hole) < 2:
            return 0.0
        v1 = RANKS.index(hole[0][0])
        v2 = RANKS.index(hole[1][0])
        s  = (v1 + v2) / 26.0
        if v1 == v2:                  s += 0.35   # pair
        if hole[0][1] == hole[1][1]:  s += 0.12   # suited
        if abs(v1 - v2) <= 2:         s += 0.08   # connected
        if max(v1, v2) >= 10:         s += 0.10   # high card
        s += self.np_random.uniform(-0.03, 0.03)
        return float(min(1.0, max(0.0, s)))
