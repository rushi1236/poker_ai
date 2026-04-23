from __future__ import annotations

import logging
import math
import sys
from datetime import datetime
from pathlib import Path
from statistics import NormalDist, fmean, variance


BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_DIR = BACKEND_DIR.parent
for path in (str(BACKEND_DIR), str(REPO_DIR)):
    if path not in sys.path:
        sys.path.insert(0, path)

try:
    import numpy as np
except Exception as error:
    raise RuntimeError("numpy is required to generate reports") from error

try:
    from bots import EasyBot, create_bot
    from bots.bots import get_model_status
    from core.poker_env import PokerEnv
    from tests.integration.test_bots_vs_bots import run_matchup
except ImportError:
    from backend.bots import EasyBot, create_bot
    from backend.bots.bots import get_model_status
    from backend.core.poker_env import PokerEnv
    from backend.tests.integration.test_bots_vs_bots import run_matchup


REPORT_DIR = Path(__file__).resolve().parent.parent / "reports"
REPORT_DIR.mkdir(exist_ok=True)


def welch_t_test(first, second):
    mean_first = fmean(first)
    mean_second = fmean(second)
    var_first = variance(first) if len(first) > 1 else 0.0
    var_second = variance(second) if len(second) > 1 else 0.0

    denominator = math.sqrt((var_first / len(first)) + (var_second / len(second)))
    if denominator == 0:
        return 0.0, float("inf"), 1.0

    t_stat = (mean_first - mean_second) / denominator
    numerator = (var_first / len(first) + var_second / len(second)) ** 2
    denominator_df = 0.0
    if len(first) > 1:
        denominator_df += ((var_first / len(first)) ** 2) / (len(first) - 1)
    if len(second) > 1:
        denominator_df += ((var_second / len(second)) ** 2) / (len(second) - 1)
    degrees_of_freedom = numerator / denominator_df if denominator_df else float("inf")
    p_value = 2 * (1 - NormalDist().cdf(abs(t_stat)))
    return t_stat, degrees_of_freedom, p_value


def stronger_winrate(results, stronger):
    return sum(1 for result in results if result["winner"] == stronger) / len(results)


def profits_for(results, player_name):
    return [result["deltas"][player_name] for result in results]


def outcomes_for(results, winner_key):
    return [1.0 if result["winner"] == winner_key else 0.0 for result in results]


def verify_obs_space():
    env = PokerEnv()
    env.reset(seed=99)
    env.hole = ["Ah", "Kh"]
    env.board = ["Qs", "Js", "2c", "", ""]
    env.pot = 240
    env.current_bet = 60
    env.player_stack = 780

    bot = EasyBot("Verifier")
    state = {
        "hole_cards": list(env.hole),
        "community_cards": [card for card in env.board if card],
        "pot": env.pot,
        "current_bet": env.current_bet,
        "player_stack": env.player_stack,
        "big_blind": 20,
    }

    env_obs = env._get_obs()
    bot_obs = bot._encode_observation(state)
    return env.observation_space.shape == (17,) and np.allclose(env_obs, bot_obs)


def format_matchup(title, stronger, results, stronger_key, weaker_key):
    stronger_outcomes = outcomes_for(results, stronger_key)
    weaker_outcomes = outcomes_for(results, weaker_key)
    _, _, p_value = welch_t_test(stronger_outcomes, weaker_outcomes)
    return {
        "title": title,
        "stronger": stronger,
        "winrate": stronger_winrate(results, stronger),
        "p_value": p_value,
    }


def main():
    logging.getLogger("backend.core.game").setLevel(logging.WARNING)
    logging.getLogger("backend.bots").setLevel(logging.WARNING)

    timestamp = datetime.now()
    model_status = get_model_status()

    medium = create_bot("MediumBot", "medium")
    easy = create_bot("EasyBot", "easy")
    hard = create_bot("HardBot", "hard")

    easy_medium_results = run_matchup(medium, easy, hands=200, seed=100)
    medium_hard_results = run_matchup(hard, medium, hands=200, seed=200)
    easy_hard_results = run_matchup(hard, easy, hands=200, seed=300)

    easy_medium = format_matchup(
        "Easy vs Medium",
        "medium",
        easy_medium_results,
        "medium",
        "easy",
    )
    medium_hard = format_matchup(
        "Medium vs Hard",
        "hard",
        medium_hard_results,
        "hard",
        "medium",
    )
    easy_hard = format_matchup(
        "Easy vs Hard",
        "hard",
        easy_hard_results,
        "hard",
        "easy",
    )

    verdict = "PASS"
    reasons = []
    if easy_medium["winrate"] <= 0.5:
        verdict = "FAIL"
        reasons.append("Medium did not beat Easy.")
    if medium_hard["winrate"] <= 0.5:
        verdict = "FAIL"
        reasons.append("Hard did not beat Medium.")
    if easy_hard["winrate"] <= 0.5:
        verdict = "FAIL"
        reasons.append("Hard did not beat Easy.")
    if not (easy_medium["p_value"] < 0.05 and medium_hard["p_value"] < 0.05 and easy_hard["p_value"] < 0.05):
        verdict = "FAIL"
        reasons.append("At least one matchup missed p < 0.05.")

    obs_ok = verify_obs_space()
    if not obs_ok:
        verdict = "FAIL"
        reasons.append("Observation encoding does not match between env and bots.")

    report = f"""# Bot Evaluation Report

- Timestamp: {timestamp.isoformat()}
- Model load status:
  - Medium PPO loaded: {model_status['medium_loaded']}
  - Hard PPO loaded: {model_status['hard_loaded']}
- Win rates:
  - Easy vs Medium: {easy_medium['stronger'].title()} {easy_medium['winrate']:.2%}
  - Medium vs Hard: {medium_hard['stronger'].title()} {medium_hard['winrate']:.2%}
  - Easy vs Hard: {easy_hard['stronger'].title()} {easy_hard['winrate']:.2%}
- Statistical significance:
  - Easy vs Medium Welch t-test p-value: {easy_medium['p_value']:.6f}
  - Medium vs Hard Welch t-test p-value: {medium_hard['p_value']:.6f}
  - Easy vs Hard Welch t-test p-value: {easy_hard['p_value']:.6f}
- Verdict: {verdict}{'' if not reasons else ' - ' + '; '.join(reasons)}
- Obs space verification: {'confirmed (17,) match between env and bots' if obs_ok else 'FAILED'}
- Warnings: {model_status['warning'] or 'None'}
"""

    output_path = REPORT_DIR / f"bot_evaluation_{timestamp:%Y-%m-%d}.md"
    output_path.write_text(report, encoding="utf-8")
    print(output_path)


if __name__ == "__main__":
    main()
