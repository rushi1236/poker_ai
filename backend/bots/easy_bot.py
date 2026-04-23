import random

from .base_bot import BaseBot, logger


class EasyBot(BaseBot):
    def __init__(self, name: str):
        super().__init__(name=name, difficulty="easy")

    def decide_action(self, game_state: dict, player_id: str) -> dict:
        state, to_call = self._standardize_state(game_state, player_id)
        if len(state["hole_cards"]) < 2 or state["player_stack"] <= 0:
            return self._default_terminal_action(to_call, state)
        return self._fallback_decide(state, to_call)

    def _fallback_decide(self, state: dict, to_call: int) -> dict:
        hand_strength = self._estimate_hand_strength(
            state["hole_cards"], state["community_cards"]
        )
        pot = max(1, state["pot"])

        if to_call == 0:
            if hand_strength > 0.65 and random.random() < 0.30:
                decision = self._raise_action(
                    state,
                    to_call,
                    self._random_raise_size(state, 0.4, 0.5),
                )
            else:
                decision = {"action": "check", "amount": 0}
        elif hand_strength < 0.25:
            decision = {"action": "fold", "amount": 0}
        elif hand_strength < 0.45:
            if to_call <= pot * 0.25:
                decision = {"action": "call", "amount": min(to_call, state["player_stack"])}
            else:
                decision = {"action": "fold", "amount": 0}
        elif hand_strength > 0.65 and random.random() < 0.30:
            decision = self._raise_action(
                state,
                to_call,
                self._random_raise_size(state, 0.4, 0.5),
            )
        else:
            if to_call <= pot * 0.55:
                decision = {"action": "call", "amount": min(to_call, state["player_stack"])}
            else:
                decision = {"action": "fold", "amount": 0}

        logger.debug(f"🟢 Easy fallback: {decision['action']}")
        return decision
