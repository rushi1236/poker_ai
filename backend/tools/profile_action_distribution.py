from __future__ import annotations

import argparse
import json
import random
from collections import Counter

try:
    from backend.bots.bots import create_bot
    from backend.core.game import PokerTable
except ImportError:
    from bots.bots import create_bot
    from core.game import PokerTable


def profile_actions(bot_name: str, opponent_name: str, hands: int, seed: int) -> dict:
    bot = create_bot(bot_name, bot_name)
    opponent = create_bot(opponent_name, opponent_name)
    counts: Counter[str] = Counter()

    for hand_num in range(1, hands + 1):
        random.seed(seed + hand_num)
        table = PokerTable(table_id=f"profile_{hand_num}")
        table.add_player(bot.name, is_bot=True, bot_difficulty=getattr(bot, "difficulty", bot_name), bot_instance=bot)
        table.add_player(opponent.name, is_bot=True, bot_difficulty=getattr(opponent, "difficulty", opponent_name), bot_instance=opponent)
        table.start_hand()
        state = table.get_state()

        steps = 0
        while state["hand_active"] and steps < 200:
            actor = state["current_player"]
            acting_bot = bot if actor == bot.name else opponent
            decision = acting_bot.decide_action(state, actor)
            action = decision.get("action", "fold")
            amount = int(decision.get("amount", 0) or 0)
            counts[action] += 1
            state = table.process_action(actor, action, amount)
            if "error" in state:
                counts["illegal"] += 1
                break
            steps += 1

    total = sum(counts.values()) or 1
    return {
        "bot": bot_name,
        "opponent": opponent_name,
        "hands": hands,
        "seed": seed,
        "counts": dict(counts),
        "rates": {action: count / total for action, count in counts.items()},
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--bot", default="medium")
    parser.add_argument("--opponent", default="easy")
    parser.add_argument("--hands", type=int, default=100)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    print(json.dumps(profile_actions(args.bot, args.opponent, args.hands, args.seed), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
