"""
Production Poker Environment — v3.1

This env remains on the legacy 18-dim / Discrete(3) public contract so the
currently deployed PPO models still have a stable inference path. Underneath
that compatibility layer, the state/accounting semantics are now much closer to
backend/core/game.py:

- heads-up blind posting matches the production table (hero = button/SB)
- per-player committed bets are tracked
- shared state/action helpers are used for parity work
- compact richer observations and legal action masks are exposed for the next
  training iteration without breaking the live model surface yet
"""

from __future__ import annotations

import gymnasium as gym
from gymnasium import spaces
import numpy as np

try:
    from treys import Card, Evaluator
except ImportError:
    from backend.treys import Card, Evaluator

try:
    from backend.core.action_abstraction import (
        calculate_to_call,
        legal_action_mask,
        legacy_raise_action_to_target,
    )
    from backend.core.state_encoder import (
        COMPACT_OBS_DIM,
        LEGACY_OBS_DIM,
        encode_compact_observation,
        encode_legacy_observation,
    )
except ImportError:
    from core.action_abstraction import (
        calculate_to_call,
        legal_action_mask,
        legacy_raise_action_to_target,
    )
    from core.state_encoder import (
        COMPACT_OBS_DIM,
        LEGACY_OBS_DIM,
        encode_compact_observation,
        encode_legacy_observation,
    )


RANKS = list("23456789TJQKA")
SUITS = list("cdhs")
_EVALUATOR = Evaluator()

REWARD_SCALE = 0.01


class PokerEnv(gym.Env):
    """Heads-up no-limit training env with production-aligned blind semantics."""

    metadata = {"render_modes": ["human"]}

    def __init__(self, opponent=None):
        super().__init__()

        # Legacy contract kept for current PPO checkpoints.
        self.observation_space = spaces.Box(
            low=0.0, high=1.0, shape=(LEGACY_OBS_DIM,), dtype=np.float32
        )
        self.action_space = spaces.Discrete(3)  # 0=fold, 1=call/check, 2=raise
        self.compact_observation_space = spaces.Box(
            low=0.0, high=1.0, shape=(COMPACT_OBS_DIM,), dtype=np.float32
        )

        self.opponent = opponent

        self.small_blind = 10
        self.big_blind = 20
        self.starting_stack = 1000
        self.max_actions = 200
        self.MAX_RAISES_PER_STREET = 4
        self.hero_on_button = True

        self.deck: list[str] = []
        self.hole: list[str] = []
        self.opponent_hole: list[str] = []
        self.board: list[str] = [""] * 5
        self.pot = 0
        self.current_bet = 0
        self.player_stack = 0
        self.opponent_stack = 0
        self.player_current_bet = 0
        self.opponent_current_bet = 0
        self.stage = 0
        self.done = False
        self.actions_taken = 0
        self.raises_this_street = 0
        self.showdowns_reached = 0
        self.last_action_name = "reset"

        self.action_counts = {
            "fold": 0,
            "check_or_call": 0,
            "raise": 0,
            "all_in": 0,
        }
        self.reward_components = {
            "fold": 0.0,
            "call": 0.0,
            "raise": 0.0,
            "showdown": 0.0,
            "timeout": 0.0,
            "illegal": 0.0,
        }

        self.np_random = np.random.RandomState()

    def reset(self, seed=None, options=None):
        self.np_random, _ = gym.utils.seeding.np_random(seed)

        self._reset_deck()
        self.hole = [self.deck.pop(), self.deck.pop()]
        self.opponent_hole = [self.deck.pop(), self.deck.pop()]

        self.board = [""] * 5
        self.pot = self.small_blind + self.big_blind
        self.current_bet = self.big_blind
        self.player_current_bet = self.small_blind
        self.opponent_current_bet = self.big_blind
        self.player_stack = self.starting_stack - self.player_current_bet
        self.opponent_stack = self.starting_stack - self.opponent_current_bet
        self.stage = 0
        self.done = False
        self.actions_taken = 0
        self.raises_this_street = 0
        self.showdowns_reached = 0
        self.last_action_name = "reset"
        self.action_counts = {key: 0 for key in self.action_counts}
        self.reward_components = {key: 0.0 for key in self.reward_components}

        return self._get_obs(), {}

    def step(self, action):
        if self.done:
            return self._get_obs(), 0.0, True, False, self._build_info()

        action = int(action)
        self.actions_taken += 1
        reward = 0.0

        if action == 2:
            if self.raises_this_street >= self.MAX_RAISES_PER_STREET:
                action = 1
            else:
                self.raises_this_street += 1

        if action == 0:  # Fold
            self.last_action_name = "fold"
            self.action_counts["fold"] += 1
            reward = self._fold_reward()
            self._record_reward_component("fold", reward)
            self.done = True

        elif action == 1:  # Call / Check
            self.last_action_name = "check_or_call"
            self.action_counts["check_or_call"] += 1
            to_call = self._to_call("player")
            if to_call > 0:
                call_amt = min(to_call, self.player_stack)
                self.pot += call_amt
                self.player_stack -= call_amt
                self.player_current_bet += call_amt
                reward = self._call_reward(call_amt)
            else:
                reward = 1.5

            self._record_reward_component("call", reward)
            if self._should_advance_street():
                self._advance_street()

        elif action == 2:  # Raise
            target_total = self._calculate_raise_size()
            raise_cost = max(0, target_total - self.player_current_bet)
            is_all_in = target_total >= self.player_current_bet + self.player_stack
            self.last_action_name = "all_in" if is_all_in else "raise"
            self.action_counts["all_in" if is_all_in else "raise"] += 1

            self.pot += raise_cost
            self.player_stack -= raise_cost
            old_bet = self.current_bet
            self.player_current_bet = target_total
            self.current_bet = target_total

            reward = self._raise_reward(raise_cost)
            self._record_reward_component("raise", reward)

            opp_action = self._opponent_response(target_total, old_bet)

            if opp_action == 0:
                reward += self.pot
                self.done = True
            elif opp_action == 1:
                opp_call = min(self._to_call("opponent"), self.opponent_stack)
                self.pot += opp_call
                self.opponent_stack -= opp_call
                self.opponent_current_bet += opp_call
                if self._should_advance_street():
                    self._advance_street()
            else:
                reraise_total = min(
                    max(target_total * 2, self.current_bet),
                    self.opponent_current_bet + self.opponent_stack,
                )
                reraise_cost = max(0, reraise_total - self.opponent_current_bet)
                self.pot += reraise_cost
                self.opponent_stack -= reraise_cost
                self.opponent_current_bet = reraise_total
                self.current_bet = reraise_total

        if self.stage >= 4:
            self.done = True
            showdown_reward = self._showdown_reward()
            reward += showdown_reward
            self._record_reward_component("showdown", showdown_reward)
        elif self.player_stack <= 0 or self.opponent_stack <= 0:
            self.done = True
            showdown_reward = self._showdown_reward()
            reward += showdown_reward
            self._record_reward_component("showdown", showdown_reward)

        if self.actions_taken >= self.max_actions:
            self.done = True
            timeout_reward = self._showdown_reward()
            reward += timeout_reward
            self._record_reward_component("timeout", timeout_reward)

        scaled_reward = float(reward * REWARD_SCALE)
        return self._get_obs(), scaled_reward, bool(self.done), False, self._build_info()

    def _build_info(self):
        return {
            "legal_action_mask": self.get_legal_action_mask().tolist(),
            "compact_obs": self._get_compact_obs(),
            "last_action_name": self.last_action_name,
            "diagnostics": self.get_diagnostics(),
        }

    def _record_reward_component(self, component: str, value: float) -> None:
        self.reward_components[component] += float(value)

    def _to_call(self, hero: str = "player") -> int:
        if hero == "player":
            return calculate_to_call(self.current_bet, self.player_current_bet)
        return calculate_to_call(self.current_bet, self.opponent_current_bet)

    def _hero_state(self, hero: str = "player") -> dict:
        is_player = hero == "player"
        player_stack = self.player_stack if is_player else self.opponent_stack
        opponent_stack = self.opponent_stack if is_player else self.player_stack
        player_current_bet = self.player_current_bet if is_player else self.opponent_current_bet
        opponent_current_bet = self.opponent_current_bet if is_player else self.player_current_bet
        stage_names = {
            0: "preflop",
            1: "flop",
            2: "turn",
            3: "river",
            4: "river",
        }
        return {
            "hole_cards": list(self.hole if is_player else self.opponent_hole),
            "community_cards": [card for card in self.board if card],
            "pot": int(self.pot),
            "current_bet": int(self.current_bet),
            "player_stack": int(player_stack),
            "opponent_stack": int(opponent_stack),
            "player_current_bet": int(player_current_bet),
            "opponent_current_bet": int(opponent_current_bet),
            "to_call": max(0, int(self.current_bet) - int(player_current_bet)),
            "stage": stage_names.get(self.stage, "river"),
            "big_blind": int(self.big_blind),
            "small_blind": int(self.small_blind),
            "on_button": bool(self.hero_on_button) if is_player else not bool(self.hero_on_button),
            "legal_action_mask": self.get_legal_action_mask(hero).tolist(),
        }

    def get_legal_action_mask(self, hero: str = "player") -> np.ndarray:
        is_player = hero == "player"
        return legal_action_mask(
            pot=self.pot,
            current_bet=self.current_bet,
            player_stack=self.player_stack if is_player else self.opponent_stack,
            player_current_bet=self.player_current_bet if is_player else self.opponent_current_bet,
            big_blind=self.big_blind,
        )

    def get_diagnostics(self) -> dict:
        total_actions = sum(self.action_counts.values()) or 1
        return {
            "actions_taken": int(self.actions_taken),
            "showdowns_reached": int(self.showdowns_reached),
            "action_counts": dict(self.action_counts),
            "action_rates": {
                action: count / total_actions
                for action, count in self.action_counts.items()
            },
            "reward_components": dict(self.reward_components),
        }

    def _opponent_response(self, raise_amt: int, old_bet: int) -> int:
        """
        Returns 0=fold, 1=call, 2=reraise.
        If self.opponent is set, delegates to it.
        Otherwise uses internal pot-odds heuristic (backward compat).
        """
        if self.opponent is not None:
            return self.opponent.respond(self)

        hand_strength = self._estimate_hand_strength(self.opponent_hole)
        amount_to_call = self._to_call("opponent")
        pot_odds = (
            amount_to_call / (self.pot + amount_to_call)
            if (self.pot + amount_to_call) > 0
            else 0.0
        )
        if hand_strength < pot_odds - 0.1:
            return 0
        if hand_strength > 0.65 and self.np_random.random() < 0.50:
            return 2
        if hand_strength > pot_odds + 0.05:
            return 1
        return 0

    def _should_advance_street(self) -> bool:
        return (
            self.current_bet == 0
            or (
                self.player_current_bet == self.current_bet
                and self.opponent_current_bet == self.current_bet
            )
            or self.player_stack == 0
            or self.opponent_stack == 0
        )

    def _calculate_raise_size(self) -> int:
        return legacy_raise_action_to_target(
            pot=self.pot,
            current_bet=self.current_bet,
            player_stack=self.player_stack,
            player_current_bet=self.player_current_bet,
            big_blind=self.big_blind,
        )

    def _advance_street(self):
        if self.stage == 0:
            if len(self.deck) >= 3:
                self.board[0:3] = [self.deck.pop() for _ in range(3)]
            self.stage = 1
        elif self.stage == 1:
            if len(self.deck) >= 1:
                self.board[3] = self.deck.pop()
            self.stage = 2
        elif self.stage == 2:
            if len(self.deck) >= 1:
                self.board[4] = self.deck.pop()
            self.stage = 3
        else:
            self.stage = 4

        self.current_bet = 0
        self.player_current_bet = 0
        self.opponent_current_bet = 0
        self.raises_this_street = 0

    def _fold_reward(self) -> float:
        strength = self._estimate_hand_strength(self.hole)
        invested = self.starting_stack - self.player_stack
        if self.current_bet > self.pot * 0.5 and strength < 0.3:
            return 5.0
        penalty = -20.0
        if strength > 0.7:
            penalty -= 50.0
        elif strength > 0.5:
            penalty -= 25.0
        penalty -= invested * 0.4
        return float(penalty)

    def _call_reward(self, call_amt: int) -> float:
        strength = self._estimate_hand_strength(self.hole)
        pot_odds = (
            call_amt / (self.pot + call_amt)
            if (self.pot + call_amt) > 0
            else 0.0
        )
        if strength > pot_odds + 0.15:
            return float(10 + (strength - pot_odds) * 30.0)
        if strength > pot_odds:
            return 5.0
        return float(-15 - (pot_odds - strength) * 20.0)

    def _raise_reward(self, raise_amt: int) -> float:
        strength = self._estimate_hand_strength(self.hole)
        if strength > 0.7:
            return float(20 + strength * 25.0)
        if strength > 0.45:
            return 8.0
        return -5.0

    def _showdown_reward(self) -> float:
        self.showdowns_reached += 1
        board = [card for card in self.board if card]
        if len(board) < 5:
            needed = 5 - len(board)
            board.extend(
                self.deck[-1 - idx]
                for idx in range(min(needed, len(self.deck)))
            )
        try:
            board_cards = [Card.new(card) for card in board]
            player_cards = [Card.new(card) for card in self.hole]
            opponent_cards = [Card.new(card) for card in self.opponent_hole]
            player_score = _EVALUATOR.evaluate(board_cards, player_cards)
            opponent_score = _EVALUATOR.evaluate(board_cards, opponent_cards)
            if player_score < opponent_score:
                return float(self.pot * 0.9)
            if player_score > opponent_score:
                invested = self.starting_stack - self.player_stack
                return float(-invested * 0.7)
            return -10.0
        except Exception:
            strength = self._estimate_hand_strength(self.hole)
            opp_strength = self._estimate_hand_strength(self.opponent_hole)
            if strength > opp_strength:
                return float(self.pot * 0.9)
            if strength < opp_strength:
                invested = self.starting_stack - self.player_stack
                return float(-invested * 0.7)
            return -10.0

    def _estimate_hand_strength(self, hole=None) -> float:
        """
        Pre-flop: rank heuristic (fast, no treys needed).
        Post-flop: use treys Evaluator for actual hand strength.
        Falls back to heuristic if treys fails.
        """
        if hole is None:
            hole = self.hole
        if not hole or len(hole) < 2:
            return 0.0

        board = [c for c in self.board if c]

        if board:
            try:
                board_cards = [Card.new(c) for c in board]
                hole_cards = [Card.new(c) for c in hole]
                score = _EVALUATOR.evaluate(board_cards, hole_cards)
                if 1 <= score <= 7462:
                    normalized = 1.0 - (score - 1) / 7461.0
                    return float(max(0.0, min(1.0, normalized)))

                rank_class = _EVALUATOR.get_rank_class(score)
                class_name = _EVALUATOR.class_to_string(rank_class)
                class_strength = {
                    "High Card": 0.18,
                    "Pair": 0.38,
                    "Two Pair": 0.52,
                    "Three of a Kind": 0.66,
                    "Straight": 0.76,
                    "Flush": 0.90,
                    "Full House": 0.95,
                    "Four of a Kind": 0.98,
                    "Straight Flush": 1.00,
                }
                return float(class_strength.get(class_name, 0.5))
            except Exception:
                pass

        try:
            value_one = RANKS.index(hole[0][0])
            value_two = RANKS.index(hole[1][0])
        except Exception:
            return 0.0

        strength = (value_one + value_two) / 26.0
        if value_one == value_two:
            strength += 0.35
        if len(hole[0]) > 1 and len(hole[1]) > 1 and hole[0][1] == hole[1][1]:
            strength += 0.12
        if abs(value_one - value_two) <= 2:
            strength += 0.08
        if max(value_one, value_two) >= 10:
            strength += 0.1
        strength += self.np_random.uniform(-0.03, 0.03)
        return float(min(1.0, max(0.0, strength)))

    def _get_obs(self) -> np.ndarray:
        return encode_legacy_observation(self._hero_state("player"))

    def _get_compact_obs(self, hero: str = "player") -> np.ndarray:
        return encode_compact_observation(self._hero_state(hero))

    def _get_opponent_obs(self) -> np.ndarray:
        return encode_legacy_observation(self._hero_state("opponent"))

    def _reset_deck(self):
        self.deck = [rank + suit for rank in RANKS for suit in SUITS]
        self.np_random.shuffle(self.deck)
