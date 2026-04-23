from core.game import PokerTable
from core.game_env_adapter import (
    compare_core_fields,
    extract_env_state,
    extract_table_player_state,
)
from core.poker_env import PokerEnv


class AlwaysCallOpponent:
    def respond(self, env) -> int:
        return 1


def _make_table():
    table = PokerTable(table_id="parity")
    table.add_player("Hero", is_bot=False)
    table.add_player("Villain", is_bot=False)
    table.start_hand()
    return table


def test_env_and_game_match_preflop_blind_invariants():
    table = _make_table()
    env = PokerEnv(opponent=AlwaysCallOpponent())
    env.reset(seed=42)

    table_state = extract_table_player_state(table, "Hero")
    env_state = extract_env_state(env, "player")

    assert compare_core_fields(table_state, env_state) == {}
    assert table_state["pot"] == env_state["pot"] == 30
    assert table_state["to_call"] == env_state["to_call"] == 10
    assert table_state["on_button"] == env_state["on_button"] is True


def test_env_and_game_match_after_hero_calls_preflop():
    table = _make_table()
    env = PokerEnv(opponent=AlwaysCallOpponent())
    env.reset(seed=42)

    table.process_action("Hero", "call")
    table.process_action("Villain", "check")
    env.step(1)

    table_state = extract_table_player_state(table, "Hero")
    env_state = extract_env_state(env, "player")

    assert compare_core_fields(table_state, env_state) == {}
    assert table_state["stage"] == env_state["stage"] == "flop"
    assert table_state["pot"] == env_state["pot"] == 40
