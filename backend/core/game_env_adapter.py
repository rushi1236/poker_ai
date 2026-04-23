from __future__ import annotations

from typing import Any, Dict

try:
    from backend.core.action_abstraction import legal_action_mask
except ImportError:
    from core.action_abstraction import legal_action_mask


def extract_table_player_state(table, player_name: str) -> Dict[str, Any]:
    """Return a hero-centric state dict from PokerTable."""
    if hasattr(table, "get_player_view"):
        return table.get_player_view(player_name)

    state = table.get_state()
    players = {player["name"]: player for player in state.get("players", [])}
    hero = players[player_name]
    opponent = next(player for name, player in players.items() if name != player_name)
    return {
        "hole_cards": list(state.get("hands", {}).get(player_name, []) or []),
        "community_cards": list(state.get("community", []) or []),
        "pot": int(state.get("pot", 0) or 0),
        "current_bet": int(state.get("current_bet", 0) or 0),
        "player_stack": int(hero.get("chips", 0) or 0),
        "opponent_stack": int(opponent.get("chips", 0) or 0),
        "player_current_bet": int(hero.get("current_bet", 0) or 0),
        "opponent_current_bet": int(opponent.get("current_bet", 0) or 0),
        "to_call": max(0, int(state.get("current_bet", 0) or 0) - int(hero.get("current_bet", 0) or 0)),
        "stage": state.get("betting_round", "preflop"),
        "big_blind": int(state.get("big_blind", 20) or 20),
        "small_blind": int(state.get("small_blind", 10) or 10),
        "on_button": hero.get("seat") == state.get("dealer_seat"),
        "legal_actions": list(state.get("legal_actions", {}).get(player_name, []) or []),
        "legal_action_mask": list(state.get("legal_action_masks", {}).get(player_name, []) or []),
    }


def extract_env_state(env, hero: str = "player") -> Dict[str, Any]:
    """Return a hero-centric state dict from PokerEnv."""
    if hasattr(env, "_hero_state"):
        return env._hero_state(hero)

    is_player = hero == "player"
    player_current_bet = int(getattr(env, "player_current_bet", 0) or 0)
    opponent_current_bet = int(getattr(env, "opponent_current_bet", 0) or 0)
    current_bet = int(getattr(env, "current_bet", 0) or 0)
    state = {
        "hole_cards": list(env.hole if is_player else env.opponent_hole),
        "community_cards": [card for card in env.board if card],
        "pot": int(env.pot),
        "current_bet": current_bet,
        "player_stack": int(env.player_stack if is_player else env.opponent_stack),
        "opponent_stack": int(env.opponent_stack if is_player else env.player_stack),
        "player_current_bet": player_current_bet if is_player else opponent_current_bet,
        "opponent_current_bet": opponent_current_bet if is_player else player_current_bet,
        "to_call": max(
            0,
            current_bet - (player_current_bet if is_player else opponent_current_bet),
        ),
        "stage": getattr(env, "stage", 0),
        "big_blind": int(getattr(env, "big_blind", 20) or 20),
        "small_blind": int(getattr(env, "small_blind", 10) or 10),
        "on_button": bool(getattr(env, "hero_on_button", True)) if is_player else not bool(getattr(env, "hero_on_button", True)),
    }
    state["legal_action_mask"] = legal_action_mask(
        pot=state["pot"],
        current_bet=state["current_bet"],
        player_stack=state["player_stack"],
        player_current_bet=state["player_current_bet"],
        big_blind=state["big_blind"],
    ).tolist()
    return state


def compare_core_fields(lhs: Dict[str, Any], rhs: Dict[str, Any]) -> Dict[str, tuple[Any, Any]]:
    """Compare the core parity fields used by env/game validation."""
    fields = (
        "pot",
        "current_bet",
        "to_call",
        "stage",
        "on_button",
        "player_current_bet",
        "opponent_current_bet",
    )
    mismatches: Dict[str, tuple[Any, Any]] = {}
    for field in fields:
        if lhs.get(field) != rhs.get(field):
            mismatches[field] = (lhs.get(field), rhs.get(field))
    return mismatches


__all__ = [
    "compare_core_fields",
    "extract_env_state",
    "extract_table_player_state",
]
