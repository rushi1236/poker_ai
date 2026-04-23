import random
from abc import ABC, abstractmethod
from typing import Dict, List, Tuple

import numpy as np

try:
    from backend.core.logging_config import setup_logging
    from backend.core.state_encoder import encode_legacy_observation
except ImportError:
    from core.logging_config import setup_logging
    from core.state_encoder import encode_legacy_observation


logger = setup_logging("backend.bots")
RANKS = list("23456789TJQKA")
SUITS = list("cdhs")
PAIR_STRENGTH = {
    12: 0.97,  # AA
    11: 0.93,  # KK
    10: 0.89,  # QQ
    9: 0.85,  # JJ
    8: 0.80,  # TT
    7: 0.74,  # 99
    6: 0.68,  # 88
    5: 0.62,  # 77
    4: 0.56,  # 66
    3: 0.50,  # 55
    2: 0.44,  # 44
    1: 0.38,  # 33
    0: 0.32,  # 22
}


class BaseBot(ABC):
    def __init__(self, name: str, difficulty: str):
        self.name = name
        self.difficulty = difficulty

    @abstractmethod
    def decide_action(self, game_state: dict, player_id: str) -> dict:
        """Returns {'action': str, 'amount': int}"""

    def _standardize_state(self, game_state: Dict, player_id: str) -> Tuple[Dict, int]:
        hands = game_state.get("hands", {})
        players = game_state.get("players", [])
        chips = game_state.get("chips", {})

        player_current_bet = int(game_state.get("player_current_bet", 0) or 0)
        if players:
            for player in players:
                if player.get("name") == player_id:
                    player_current_bet = int(player.get("current_bet", 0) or 0)
                    break

        state = {
            "hole_cards": list(hands.get(player_id, game_state.get("hole_cards", [])) or []),
            "community_cards": list(
                game_state.get("community", game_state.get("community_cards", [])) or []
            ),
            "pot": int(game_state.get("pot", 0) or 0),
            "current_bet": int(game_state.get("current_bet", 0) or 0),
            "player_stack": int(chips.get(player_id, game_state.get("player_stack", 0)) or 0),
            "stage": game_state.get("betting_round", game_state.get("stage", "preflop")),
            "big_blind": int(game_state.get("big_blind", 20) or 20),
            "player_current_bet": player_current_bet,
        }
        to_call = max(0, state["current_bet"] - player_current_bet)
        state["to_call"] = to_call
        return state, to_call

    def _default_terminal_action(self, to_call: int, state: Dict) -> Dict:
        if state["player_stack"] <= 0:
            return {"action": "check" if to_call == 0 else "fold", "amount": 0}
        if to_call == 0:
            return {"action": "check", "amount": 0}
        return {"action": "fold", "amount": 0}

    def _estimate_hand_strength(self, hole: List[str], community: List[str]) -> float:
        """Community-aware strength: pre-flop uses rank heuristics,
        post-flop adds board texture bonuses. Not a full hand evaluator —
        treys is used at showdown in poker_env.py."""
        if not hole or len(hole) < 2:
            return 0.0

        try:
            value_one = RANKS.index(hole[0][0])
            value_two = RANKS.index(hole[1][0])
        except (TypeError, ValueError, IndexError):
            return 0.0

        if value_one == value_two:
            base = PAIR_STRENGTH.get(value_one, 0.50)
            if not community:
                return min(1.0, base + (0.01 if hole[0][1] == hole[1][1] else 0.0))
            strength = base
        else:
            strength = (value_one + value_two) / 26.0

            if hole[0][1] == hole[1][1]:
                strength += 0.1

            if abs(value_one - value_two) <= 2:
                strength += 0.1

        if community:
            board_ranks = [RANKS.index(card[0]) for card in community if card]
            hole_ranks = [value_one, value_two]

            if any(rank in board_ranks for rank in hole_ranks):
                strength += 0.15

            if sum(1 for rank in hole_ranks if rank in board_ranks) == 2:
                strength += 0.15

            hole_suits = [hole[0][1], hole[1][1]]
            board_suits = [card[1] for card in community if card]
            for suit in set(hole_suits):
                if hole_suits.count(suit) + board_suits.count(suit) >= 4:
                    strength += 0.12
                    break

            if any(abs(hole_rank - board_rank) <= 4 for hole_rank in hole_ranks for board_rank in board_ranks):
                strength += 0.08

        return min(1.0, strength)

    def _encode_observation(self, state: Dict) -> np.ndarray:
        """
        18-dim observation — must stay identical to PokerEnv._get_obs().
        [0-3]   hole card rank/suit (2 cards)
        [4-8]   community card ranks
        [9-13]  community card suits
        [14]    pot / 2000.0
        [15]    current_bet / 500.0
        [16]    player_stack / 1000.0
        [17]    stage / 3.0  (0=preflop,1=flop,2=turn,3=river)
        """
        return encode_legacy_observation(state)

    def _raise_action(self, state: Dict, to_call: int, amount: int) -> Dict:
        stack = max(0, int(state["player_stack"]))
        big_blind = max(1, int(state["big_blind"]))
        current_bet = max(0, int(state["current_bet"]))
        player_current_bet = max(0, int(state.get("player_current_bet", 0)))
        max_total = player_current_bet + stack

        if stack <= 0 or max_total <= current_bet:
            return self._default_terminal_action(to_call, state)

        minimum_raise = max(big_blind, current_bet * 2 if current_bet > 0 else big_blind * 2)
        desired_amount = max(int(amount), current_bet + max(big_blind, to_call))
        if desired_amount < minimum_raise and max_total >= minimum_raise:
            desired_amount = minimum_raise

        final_amount = min(desired_amount, max_total)

        if final_amount < big_blind or final_amount <= current_bet:
            return self._passive_action(to_call, state)

        return {"action": "raise", "amount": final_amount}

    def _passive_action(self, to_call: int, state: Dict) -> Dict:
        if to_call == 0:
            return {"action": "check", "amount": 0}

        if state["player_stack"] <= 0:
            return {"action": "fold", "amount": 0}

        return {"action": "call", "amount": min(to_call, state["player_stack"])}

    def _decide_rl(self, state, to_call, model, deterministic, raise_mult):
        obs = self._encode_observation(state)
        try:
            action, _ = model.predict(obs, deterministic=deterministic)
            action = int(action)
        except Exception as error:
            logger.error(f"PPO predict failed: {error}, falling back")
            return self._fallback_decide(state, to_call)

        pot = state["pot"]
        stack = state["player_stack"]
        big_blind = state["big_blind"]
        current_bet = max(0, int(state["current_bet"]))
        player_current_bet = max(0, int(state.get("player_current_bet", 0)))
        max_total = player_current_bet + stack

        if action == 0:
            if to_call == 0:
                return {"action": "check", "amount": 0}
            if to_call < big_blind:
                return {"action": "call", "amount": to_call}
            return {"action": "fold", "amount": 0}

        if action == 1:
            if to_call == 0:
                return {"action": "check", "amount": 0}
            return {"action": "call", "amount": min(to_call, stack)}

        amount = int(pot * raise_mult)
        minimum_target = max(big_blind * 2, current_bet * 2 if current_bet > 0 else big_blind * 2)
        amount = max(amount, minimum_target, current_bet + max(big_blind, to_call))
        amount = min(amount, max_total)
        if amount < big_blind or amount <= current_bet or stack <= 0:
            return self._passive_action(to_call, state)
        return {"action": "raise", "amount": amount}

    def _random_raise_size(self, state: Dict, low_mult: float, high_mult: float) -> int:
        pot = max(state["pot"], state["big_blind"])
        return int(pot * random.uniform(low_mult, high_mult))

    def _fallback_decide(self, state: Dict, to_call: int) -> Dict:
        raise NotImplementedError
