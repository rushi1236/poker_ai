from __future__ import annotations

import json
import sys

try:
    from backend.core.game import PokerTable
    from backend.core.poker_env import PokerEnv
    from backend.core.game_env_adapter import (
        compare_core_fields,
        extract_env_state,
        extract_table_player_state,
    )
except ImportError:
    from core.game import PokerTable
    from core.poker_env import PokerEnv
    from core.game_env_adapter import (
        compare_core_fields,
        extract_env_state,
        extract_table_player_state,
    )


class AlwaysCallOpponent:
    def respond(self, env) -> int:
        return 1


def validate_once(seed: int = 42) -> dict:
    env = PokerEnv(opponent=AlwaysCallOpponent())
    env.reset(seed=seed)

    table = PokerTable(table_id=f"parity_{seed}")
    table.add_player("Hero", is_bot=False)
    table.add_player("Villain", is_bot=False)
    table.start_hand()

    table_state = extract_table_player_state(table, "Hero")
    env_state = extract_env_state(env, "player")

    initial_mismatches = compare_core_fields(table_state, env_state)

    table.process_action("Hero", "call")
    table.process_action("Villain", "check")
    env.step(1)

    table_after = extract_table_player_state(table, "Hero")
    env_after = extract_env_state(env, "player")
    post_call_mismatches = compare_core_fields(table_after, env_after)

    return {
        "seed": seed,
        "initial": {
            "table": table_state,
            "env": env_state,
            "mismatches": initial_mismatches,
        },
        "after_hero_call": {
            "table": table_after,
            "env": env_after,
            "mismatches": post_call_mismatches,
        },
    }


def main() -> int:
    report = validate_once()
    print(json.dumps(report, indent=2, sort_keys=True))
    all_mismatches = report["initial"]["mismatches"] or report["after_hero_call"]["mismatches"]
    return 0 if not all_mismatches else 1


if __name__ == "__main__":
    sys.exit(main())
