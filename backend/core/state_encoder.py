from __future__ import annotations

from typing import Any, Mapping, Sequence

import numpy as np


RANKS = list("23456789TJQKA")
SUITS = list("cdhs")
STAGE_MAP = {
    "preflop": 0,
    "flop": 1,
    "turn": 2,
    "river": 3,
    "showdown": 3,
}

LEGACY_OBS_DIM = 18
COMPACT_OBS_DIM = 28
LEGAL_ACTION_DIM = 5


def stage_to_index(stage: Any) -> int:
    """Coerce string/int/enum betting-round values into 0..3."""
    if stage is None:
        return 0
    if hasattr(stage, "value"):
        stage = stage.value
    if isinstance(stage, str):
        return STAGE_MAP.get(stage.lower(), 0)
    try:
        return max(0, min(int(stage), 3))
    except (TypeError, ValueError):
        return 0


def normalize_stage(stage: Any) -> float:
    return stage_to_index(stage) / 3.0


def _safe_index(values: Sequence[str], token: str | None) -> int | None:
    if not token:
        return None
    try:
        return values.index(token)
    except ValueError:
        return None


def _encode_card_pair(obs: np.ndarray, offset: int, card: str | None) -> None:
    if not card or len(card) < 2:
        return
    rank_idx = _safe_index(RANKS, card[0])
    suit_idx = _safe_index(SUITS, card[1])
    if rank_idx is not None:
        obs[offset] = rank_idx / 12.0
    if suit_idx is not None:
        obs[offset + 1] = suit_idx / 3.0


def _coerce_mask(mask: Any) -> np.ndarray:
    coerced = np.zeros(LEGAL_ACTION_DIM, dtype=np.float32)
    if mask is None:
        return coerced
    for index, value in enumerate(list(mask)[:LEGAL_ACTION_DIM]):
        coerced[index] = 1.0 if float(value) > 0.0 else 0.0
    return coerced


def encode_legacy_observation(state: Mapping[str, Any]) -> np.ndarray:
    """
    Legacy 18-dim observation used by the currently deployed PPO models.
    This remains the compatibility path until retraining migrates to the
    richer compact encoder.
    """
    obs = np.zeros(LEGACY_OBS_DIM, dtype=np.float32)
    hole = list(state.get("hole_cards", []) or [])
    community = list(state.get("community_cards", []) or [])

    if len(hole) >= 2:
        _encode_card_pair(obs, 0, hole[0])
        _encode_card_pair(obs, 2, hole[1])

    for index, card in enumerate(community[:5]):
        if not card or len(card) < 2:
            continue
        rank_idx = _safe_index(RANKS, card[0])
        suit_idx = _safe_index(SUITS, card[1])
        if rank_idx is not None:
            obs[4 + index] = rank_idx / 12.0
        if suit_idx is not None:
            obs[9 + index] = suit_idx / 3.0

    obs[14] = min(max(float(state.get("pot", 0) or 0), 0.0) / 2000.0, 1.0)
    obs[15] = min(max(float(state.get("current_bet", 0) or 0), 0.0) / 500.0, 1.0)
    obs[16] = min(max(float(state.get("player_stack", 0) or 0), 0.0) / 1000.0, 1.0)
    obs[17] = normalize_stage(state.get("stage", "preflop"))
    return obs


def encode_compact_observation(state: Mapping[str, Any]) -> np.ndarray:
    """
    Compact next-step encoder for env/game parity work.

    Layout:
    [0:4]   hero hole cards
    [4:14]  community cards
    [14]    pot
    [15]    table current bet
    [16]    hero stack
    [17]    villain stack
    [18]    hero current bet
    [19]    villain current bet
    [20]    to_call
    [21]    street
    [22]    on_button flag
    [23:28] legal action mask (fold, check/call, 1/2 pot, pot, all-in)
    """
    obs = np.zeros(COMPACT_OBS_DIM, dtype=np.float32)
    hole = list(state.get("hole_cards", []) or [])
    community = list(state.get("community_cards", []) or [])

    if len(hole) >= 2:
        _encode_card_pair(obs, 0, hole[0])
        _encode_card_pair(obs, 2, hole[1])

    for index, card in enumerate(community[:5]):
        if not card or len(card) < 2:
            continue
        rank_idx = _safe_index(RANKS, card[0])
        suit_idx = _safe_index(SUITS, card[1])
        if rank_idx is not None:
            obs[4 + index] = rank_idx / 12.0
        if suit_idx is not None:
            obs[9 + index] = suit_idx / 3.0

    obs[14] = min(max(float(state.get("pot", 0) or 0), 0.0) / 2000.0, 1.0)
    obs[15] = min(max(float(state.get("current_bet", 0) or 0), 0.0) / 500.0, 1.0)
    obs[16] = min(max(float(state.get("player_stack", 0) or 0), 0.0) / 1000.0, 1.0)
    obs[17] = min(max(float(state.get("opponent_stack", 0) or 0), 0.0) / 1000.0, 1.0)
    obs[18] = min(max(float(state.get("player_current_bet", 0) or 0), 0.0) / 500.0, 1.0)
    obs[19] = min(max(float(state.get("opponent_current_bet", 0) or 0), 0.0) / 500.0, 1.0)
    obs[20] = min(max(float(state.get("to_call", 0) or 0), 0.0) / 500.0, 1.0)
    obs[21] = normalize_stage(state.get("stage", "preflop"))
    obs[22] = 1.0 if bool(state.get("on_button", False)) else 0.0
    obs[23:28] = _coerce_mask(state.get("legal_action_mask"))
    return obs


__all__ = [
    "RANKS",
    "SUITS",
    "LEGACY_OBS_DIM",
    "COMPACT_OBS_DIM",
    "LEGAL_ACTION_DIM",
    "encode_legacy_observation",
    "encode_compact_observation",
    "normalize_stage",
    "stage_to_index",
]
