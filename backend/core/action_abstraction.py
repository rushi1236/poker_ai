from __future__ import annotations

from typing import Any

import numpy as np


FOLD = 0
CHECK_CALL = 1
RAISE_HALF_POT = 2
RAISE_POT = 3
ALL_IN = 4

ACTION_NAMES = (
    "fold",
    "check_or_call",
    "raise_half_pot",
    "raise_pot",
    "all_in",
)


def calculate_to_call(current_bet: int, player_current_bet: int) -> int:
    return max(0, int(current_bet) - int(player_current_bet))


def minimum_raise_total(current_bet: int, big_blind: int) -> int:
    big_blind = max(1, int(big_blind))
    current_bet = max(0, int(current_bet))
    if current_bet > 0:
        return max(big_blind * 2, current_bet * 2)
    return big_blind * 2


def _max_total(player_current_bet: int, player_stack: int) -> int:
    return max(0, int(player_current_bet)) + max(0, int(player_stack))


def _safe_ratio_target(
    ratio: float,
    pot: int,
    current_bet: int,
    player_current_bet: int,
    player_stack: int,
    big_blind: int,
) -> int:
    max_total = _max_total(player_current_bet, player_stack)
    if max_total <= current_bet:
        return int(current_bet)

    desired_total = int(max(1, current_bet) + max(pot, big_blind) * ratio)
    desired_total = max(desired_total, minimum_raise_total(current_bet, big_blind))
    return min(desired_total, max_total)


def legal_action_mask(
    *,
    pot: int,
    current_bet: int,
    player_stack: int,
    player_current_bet: int = 0,
    big_blind: int = 20,
) -> np.ndarray:
    """
    Five-action legal mask:
    fold, check/call, raise-half-pot, raise-pot, all-in
    """
    mask = np.zeros(len(ACTION_NAMES), dtype=np.float32)
    player_stack = max(0, int(player_stack))
    current_bet = max(0, int(current_bet))
    player_current_bet = max(0, int(player_current_bet))
    to_call = calculate_to_call(current_bet, player_current_bet)

    if player_stack <= 0:
        if to_call == 0:
            mask[CHECK_CALL] = 1.0
        return mask

    if to_call > 0:
        mask[FOLD] = 1.0

    mask[CHECK_CALL] = 1.0

    half_total = _safe_ratio_target(
        0.5, pot, current_bet, player_current_bet, player_stack, big_blind
    )
    pot_total = _safe_ratio_target(
        1.0, pot, current_bet, player_current_bet, player_stack, big_blind
    )
    all_in_total = _max_total(player_current_bet, player_stack)

    if half_total > current_bet and half_total > player_current_bet:
        mask[RAISE_HALF_POT] = 1.0
    if pot_total > current_bet and pot_total > player_current_bet:
        mask[RAISE_POT] = 1.0
    if all_in_total > player_current_bet:
        mask[ALL_IN] = 1.0

    return mask


def action_name(action: int | str) -> str:
    if isinstance(action, str):
        normalized = action.lower()
        aliases = {
            "call": "check_or_call",
            "check": "check_or_call",
            "raise": "raise_pot",
            "half_pot": "raise_half_pot",
            "pot": "raise_pot",
        }
        return aliases.get(normalized, normalized)
    return ACTION_NAMES[int(action)]


def _passive_move(to_call: int, player_stack: int) -> dict[str, int | str]:
    if to_call == 0:
        return {"action": "check", "amount": 0}
    if player_stack <= 0:
        return {"action": "fold", "amount": 0}
    return {"action": "call", "amount": min(to_call, player_stack)}


def abstract_action_to_table_move(
    action: int | str,
    *,
    pot: int,
    current_bet: int,
    player_stack: int,
    player_current_bet: int = 0,
    big_blind: int = 20,
) -> dict[str, int | str]:
    """
    Convert a compact abstract action into the PokerTable action contract.
    Raise amounts are total target bet levels, not increments.
    """
    action = action_name(action)
    player_stack = max(0, int(player_stack))
    current_bet = max(0, int(current_bet))
    player_current_bet = max(0, int(player_current_bet))
    to_call = calculate_to_call(current_bet, player_current_bet)

    if action == "fold":
        if to_call == 0:
            return {"action": "check", "amount": 0}
        return {"action": "fold", "amount": 0}

    if action == "check_or_call":
        return _passive_move(to_call, player_stack)

    if action == "all_in":
        max_total = _max_total(player_current_bet, player_stack)
        if max_total <= current_bet:
            return _passive_move(to_call, player_stack)
        return {"action": "raise", "amount": max_total}

    ratio = 0.5 if action == "raise_half_pot" else 1.0
    target_total = _safe_ratio_target(
        ratio, pot, current_bet, player_current_bet, player_stack, big_blind
    )
    if target_total <= current_bet or target_total <= player_current_bet:
        return _passive_move(to_call, player_stack)
    return {"action": "raise", "amount": target_total}


def legacy_raise_action_to_target(
    *,
    pot: int,
    current_bet: int,
    player_stack: int,
    player_current_bet: int = 0,
    big_blind: int = 20,
) -> int:
    """
    Compatibility path for the current Discrete(3) env.
    Maps the single 'raise' action onto the richer pot-sized abstraction.
    """
    move = abstract_action_to_table_move(
        RAISE_POT,
        pot=pot,
        current_bet=current_bet,
        player_stack=player_stack,
        player_current_bet=player_current_bet,
        big_blind=big_blind,
    )
    return int(move.get("amount", current_bet))


__all__ = [
    "ACTION_NAMES",
    "ALL_IN",
    "CHECK_CALL",
    "FOLD",
    "RAISE_HALF_POT",
    "RAISE_POT",
    "abstract_action_to_table_move",
    "action_name",
    "calculate_to_call",
    "legal_action_mask",
    "legacy_raise_action_to_target",
    "minimum_raise_total",
]
