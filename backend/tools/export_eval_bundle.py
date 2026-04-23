from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from bots.bots import create_bot
    from evaluation.schema import DEFAULT_MATCHUPS
    from evaluation.tournament import run_matchup
except ImportError:
    from backend.bots.bots import create_bot
    from backend.evaluation.schema import DEFAULT_MATCHUPS
    from backend.evaluation.tournament import run_matchup


BACKEND_DIR = Path(__file__).resolve().parents[1]
REPORT_PATH = BACKEND_DIR / "data/eval/evaluation_report.json"
OUTPUT_PATH = BACKEND_DIR / "data/eval/representative_hands.json"


def _quiet_logs() -> None:
    for name in ("backend.core.game", "core.game", "backend.bots", "bots"):
        logging.getLogger(name).setLevel(logging.WARNING)


def export_representative_hands(
    *,
    output_path: Path = OUTPUT_PATH,
    report_path: Path = REPORT_PATH,
    hands_per_matchup: int = 4,
    seed: int = 20260422,
) -> Path:
    _quiet_logs()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    exported_hands = []
    for difficulty_a, difficulty_b in DEFAULT_MATCHUPS:
        bot_a = create_bot("bot_a", difficulty_a)
        bot_b = create_bot("bot_b", difficulty_b)
        results = run_matchup(bot_a, bot_b, n_hands=hands_per_matchup, seed=seed)
        matchup_key = f"{difficulty_a}_vs_{difficulty_b}"
        for result in results:
            exported_hands.append(
                {
                    "id": f"{matchup_key}_{result['seed']}_{result['hand_num']}",
                    "matchup_key": matchup_key,
                    "seed": result["seed"],
                    "hand_num": result["hand_num"],
                    "winner": result["winner"],
                    "pot": result["pot"],
                    "bot_a_profit": result["bot_a_profit"],
                    "bot_b_profit": result["bot_b_profit"],
                    "n_actions": result["n_actions"],
                    "went_to_showdown": result["went_to_showdown"],
                    "action_log": result.get("action_log", []),
                }
            )

    payload = {
        "generated_at": datetime.now().isoformat(),
        "source": str(report_path),
        "hands": exported_hands,
    }
    output_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return output_path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--hands-per-matchup", type=int, default=4)
    parser.add_argument("--seed", type=int, default=20260422)
    parser.add_argument("--output", type=Path, default=OUTPUT_PATH)
    args = parser.parse_args()

    path = export_representative_hands(
        output_path=args.output,
        hands_per_matchup=args.hands_per_matchup,
        seed=args.seed,
    )
    print(f"Representative hands written to: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
