import random

from .base_bot import BaseBot, logger


class MediumBot(BaseBot):
    def __init__(self, name: str, model=None):
        super().__init__(name=name, difficulty="medium")
        self.model = model
        if self.model is not None:
            assert self.model.observation_space.shape == (18,), (
                f"Obs space mismatch: expected (18,) got {self.model.observation_space.shape}"
            )

    def decide_action(self, game_state: dict, player_id: str) -> dict:
        state, to_call = self._standardize_state(game_state, player_id)
        if len(state["hole_cards"]) < 2 or state["player_stack"] <= 0:
            return self._default_terminal_action(to_call, state)
        if self.model is not None:
            return self._decide_rl(
                state,
                to_call,
                model=self.model,
                deterministic=False,
                raise_mult=0.6,
            )
        return self._fallback_decide(state, to_call)

    def _fallback_decide(self, state: dict, to_call: int) -> dict:
        hand_strength = self._estimate_hand_strength(
            state["hole_cards"], state["community_cards"]
        )
        denominator = state["pot"] + to_call
        pot_odds = (to_call / denominator) if denominator > 0 else 0.0

        if to_call == 0 and state["pot"] > state["big_blind"] * 3 and random.random() < 0.08:
            decision = self._raise_action(state, to_call, int(state["pot"] * 0.6))
        elif to_call == 0:
            if hand_strength > 0.55 and random.random() < 0.25:
                decision = self._raise_action(state, to_call, int(max(state["pot"], 1) * 0.6))
            else:
                decision = {"action": "check", "amount": 0}
        elif hand_strength < pot_odds - 0.1:
            decision = {"action": "fold", "amount": 0}
        elif hand_strength > 0.55 and random.random() < 0.25:
            decision = self._raise_action(state, to_call, int(max(state["pot"], 1) * 0.6))
        elif hand_strength > pot_odds + 0.05:
            decision = {"action": "call", "amount": min(to_call, state["player_stack"])}
        else:
            decision = {"action": "call", "amount": min(to_call, state["player_stack"])}

        logger.debug(f"🟡 Medium fallback: {decision['action']}")
        return decision
