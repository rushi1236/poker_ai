import random

from .base_bot import BaseBot, logger


class HardBot(BaseBot):
    def __init__(self, name: str, model=None):
        super().__init__(name=name, difficulty="hard")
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
                deterministic=True,
                raise_mult=0.9,
            )
        return self._fallback_decide(state, to_call)

    def _fallback_decide(self, state: dict, to_call: int) -> dict:
        hand_strength = self._estimate_hand_strength(
            state["hole_cards"], state["community_cards"]
        )
        pot = max(1, state["pot"])
        denominator = pot + to_call
        pot_odds = (to_call / denominator) if denominator > 0 else 0.0
        small_bet = to_call > 0 and to_call < pot * 0.25

        # 3-bet when facing a raise with strong hands
        if to_call > 0 and hand_strength > 0.65:
            three_bet_size = int(pot * 1.0 + to_call * 3)
            decision = self._raise_action(state, to_call, three_bet_size)
            logger.debug(f"🔴 Hard 3-bet: {decision}")
            return decision

        if to_call == 0:
            if hand_strength > 0.55:
                decision = self._raise_action(
                    state,
                    to_call,
                    self._random_raise_size(state, 0.75, 1.0),
                )
            elif random.random() < 0.15:
                decision = self._raise_action(state, to_call, int(pot * 0.75))
            else:
                decision = {"action": "check", "amount": 0}
        elif hand_strength > 0.65:
            decision = self._raise_action(state, to_call, int(pot * 1.0))
        elif small_bet:
            decision = {"action": "call", "amount": min(to_call, state["player_stack"])}
        elif random.random() < 0.15:
            decision = self._raise_action(
                state,
                to_call,
                self._random_raise_size(state, 0.75, 1.0),
            )
        elif hand_strength > pot_odds + 0.1:
            decision = {"action": "call", "amount": min(to_call, state["player_stack"])}
        elif hand_strength > 0.45 and to_call <= pot * 0.60:
            decision = {"action": "call", "amount": min(to_call, state["player_stack"])}
        else:
            decision = {"action": "fold", "amount": 0}

        logger.debug(f"🔴 Hard fallback: {decision['action']}")
        return decision
