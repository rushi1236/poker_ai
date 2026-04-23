from __future__ import annotations

import argparse
import random
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, Iterable, List, Tuple


BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_DIR = BACKEND_DIR.parent
for path in (str(BACKEND_DIR), str(REPO_DIR)):
    if path not in sys.path:
        sys.path.insert(0, path)


DEFAULT_MATCHUP_SEEDS = {
    ("hard", "medium"): 200,
    ("hard", "easy"): 300,
    ("medium", "easy"): 100,
}


def verify_models_or_abort():
    """
    Must be called at script start before any matchup runs.
    Loads models via bots.py and checks both are PPO instances, not fallback.
    Aborts with sys.exit(1) if either model is missing.
    """
    import sys as _sys

    try:
        from stable_baselines3 import PPO
    except Exception as error:
        print(f"\n❌ ABORTING: stable_baselines3 import failed: {error}")
        _sys.exit(1)

    try:
        from bots.bots import _load_global_models, get_model_status
        import bots.bots as bots_module
    except ImportError:
        from backend.bots.bots import _load_global_models, get_model_status
        import backend.bots.bots as bots_module

    _load_global_models()
    status = get_model_status()

    print("\n" + "=" * 60)
    print("MODEL VERIFICATION")
    print("=" * 60)
    print(
        f"Medium PPO: {'✅ LOADED — real trained model' if status['medium_loaded'] else '❌ NOT LOADED'}"
    )
    print(f"  Path: {status['medium_path']}")
    print(
        f"Hard PPO:   {'✅ LOADED — real trained model' if status['hard_loaded'] else '❌ NOT LOADED'}"
    )
    print(f"  Path: {status['hard_path']}")

    medium_model = bots_module._PPO_MEDIUM_MODEL
    hard_model = bots_module._PPO_HARD_MODEL

    if medium_model is not None:
        if not isinstance(medium_model, PPO):
            print("\n❌ ABORTING: Medium model is not an SB3 PPO instance.")
            _sys.exit(1)
        print(f"Medium timesteps trained: {medium_model.num_timesteps:,}")
        print(f"Medium obs space: {medium_model.observation_space.shape}")
        assert medium_model.observation_space.shape == (17,), "ABORT: Medium obs space wrong"
        assert (
            medium_model.num_timesteps > 500000
        ), f"ABORT: Medium model only has {medium_model.num_timesteps} steps — likely wrong file"

    if hard_model is not None:
        if not isinstance(hard_model, PPO):
            print("\n❌ ABORTING: Hard model is not an SB3 PPO instance.")
            _sys.exit(1)
        print(f"Hard timesteps trained:   {hard_model.num_timesteps:,}")
        print(f"Hard obs space: {hard_model.observation_space.shape}")
        assert hard_model.observation_space.shape == (17,), "ABORT: Hard obs space wrong"
        assert (
            hard_model.num_timesteps > 2000000
        ), f"ABORT: Hard model only has {hard_model.num_timesteps} steps — likely wrong file"

    if not status["medium_loaded"] or not status["hard_loaded"]:
        print("\n❌ ABORTING: Both PPO models must be loaded to run head_to_head.")
        print("   This script does not accept heuristic fallback results.")
        print("   Fix model loading first, then rerun.")
        _sys.exit(1)

    print("\n✅ Both PPO models verified. Proceeding with evaluation.")
    print("=" * 60 + "\n")

    return medium_model, hard_model


def _seed_matchup_rng(seed: int) -> None:
    random.seed(seed)

    try:
        import numpy as np

        np.random.seed(seed)
    except Exception:
        pass

    try:
        import torch

        torch.manual_seed(seed)
        if torch.cuda.is_available():
            torch.cuda.manual_seed_all(seed)
    except Exception:
        pass


def _decision_to_action_string(decision: dict) -> str:
    action = decision.get("action")
    amount = int(decision.get("amount", 0) or 0)
    if action in {"fold", "check", "call"}:
        return action
    if action in {"raise", "bet"}:
        return f"raise {amount}"
    raise ValueError(f"Unsupported action: {decision}")


def simulate_hand(bot1, bot2, env) -> dict:
    """
    Run one complete hand using both bot policies.
    Returns: {'winner': 'bot1'|'bot2'|'tie', 'profit_bot1': int, 'actions': int}
    """
    try:
        from core.game import PokerTable
    except ImportError:
        from backend.core.game import PokerTable

    table = PokerTable(table_id="head_to_head")
    hand_number = getattr(simulate_hand, "_hand_number", 0)
    table.dealer_seat = hand_number % 2
    simulate_hand._hand_number = hand_number + 1

    table.add_player(bot1.name, is_bot=True, bot_difficulty=bot1.difficulty, bot_instance=bot1)
    table.add_player(bot2.name, is_bot=True, bot_difficulty=bot2.difficulty, bot_instance=bot2)

    starting_stacks = {player.name: player.chips for player in table.players}
    table.start_hand()

    actions = 0
    while table.hand_active and actions < env.max_actions:
        current_player = table.players[table.current_actor_index]
        if current_player.folded or current_player.all_in:
            next_index = table._get_next_actor_index()
            if next_index < 0:
                break
            table.current_player_idx = next_index
            continue

        decision = current_player.bot_instance.decide_action(table.get_state(), current_player.name)
        result = table.player_action(current_player.name, _decision_to_action_string(decision))
        if not result.get("ok"):
            raise RuntimeError(f"Bot action failed: {result} for {decision}")
        actions += 1

    if actions >= env.max_actions:
        raise RuntimeError(f"Hand exceeded action cap ({env.max_actions})")

    profit_bot1 = 0
    profit_bot2 = 0
    for player in table.players:
        delta = player.chips - starting_stacks[player.name]
        if player.name == bot1.name:
            profit_bot1 = delta
        elif player.name == bot2.name:
            profit_bot2 = delta

    if profit_bot1 > profit_bot2:
        winner = "bot1"
    elif profit_bot2 > profit_bot1:
        winner = "bot2"
    else:
        winner = "tie"

    return {"winner": winner, "profit_bot1": profit_bot1, "actions": actions}


def run_matchup(diff1: str, diff2: str, n_hands: int = 500) -> dict:
    try:
        from bots.bots import create_bot
        from core.poker_env import PokerEnv
    except ImportError:
        from backend.bots.bots import create_bot
        from backend.core.poker_env import PokerEnv

    import numpy as np
    from scipy import stats

    seed = DEFAULT_MATCHUP_SEEDS.get((diff1, diff2), 2026)
    _seed_matchup_rng(seed)

    print(f"\nRunning {diff1.upper()} vs {diff2.upper()} — {n_hands} hands")
    print("-" * 50)

    bot1 = create_bot("Bot1", diff1)
    bot2 = create_bot("Bot2", diff2)

    bot1_mode = "PPO" if getattr(bot1, "model", None) is not None else "HEURISTIC"
    bot2_mode = "PPO" if getattr(bot2, "model", None) is not None else "HEURISTIC"
    print(f"  Bot1 ({diff1}): {bot1_mode}")
    print(f"  Bot2 ({diff2}): {bot2_mode}")

    if diff1 in ("medium", "hard") and bot1_mode == "HEURISTIC":
        raise RuntimeError(
            f"ABORT: {diff1} bot is using heuristic fallback. Models not loaded correctly."
        )
    if diff2 in ("medium", "hard") and bot2_mode == "HEURISTIC":
        raise RuntimeError(
            f"ABORT: {diff2} bot is using heuristic fallback. Models not loaded correctly."
        )

    env = PokerEnv()
    simulate_hand._hand_number = 0

    results: List[str] = []
    profits: List[int] = []
    hand_outcomes: List[float] = []
    action_counts: List[int] = []

    for hand_index in range(n_hands):
        result = simulate_hand(bot1, bot2, env)
        results.append(result["winner"])
        profits.append(result["profit_bot1"])
        action_counts.append(result["actions"])

        if result["winner"] == "bot1":
            hand_outcomes.append(1.0)
        elif result["winner"] == "bot2":
            hand_outcomes.append(0.0)
        else:
            hand_outcomes.append(0.5)

        if (hand_index + 1) % 100 == 0:
            wins = results.count("bot1")
            rate = 100 * wins / (hand_index + 1)
            print(f"  Hand {hand_index + 1:4d}/{n_hands} — {diff1} wins: {wins:3d} ({rate:.1f}%)")

    wins_bot1 = results.count("bot1")
    wins_bot2 = results.count("bot2")
    ties = results.count("tie")
    winrate = wins_bot1 / n_hands

    se = np.sqrt(winrate * (1 - winrate) / n_hands)
    ci_low = max(0.0, winrate - 1.96 * se)
    ci_high = min(1.0, winrate + 1.96 * se)

    profits_bot2 = [-p for p in profits]
    t_stat, p_value = stats.ttest_ind(profits, profits_bot2, equal_var=False)

    return {
        "bot1_difficulty": diff1,
        "bot2_difficulty": diff2,
        "n_hands": n_hands,
        "wins_bot1": wins_bot1,
        "wins_bot2": wins_bot2,
        "ties": ties,
        "winrate_bot1": winrate,
        "ci_low": ci_low,
        "ci_high": ci_high,
        "avg_profit_bot1": float(np.mean(profits)),
        "std_profit": float(np.std(profits)),
        "t_stat": float(t_stat),
        "p_value": float(p_value),
        "significant": bool(p_value < 0.05),
        "profits": profits,
        "hand_outcomes": hand_outcomes,
        "avg_actions": float(np.mean(action_counts)),
        "bot1_mode": bot1_mode,
        "bot2_mode": bot2_mode,
    }


def print_result(r: dict):
    d1 = r["bot1_difficulty"].upper()
    d2 = r["bot2_difficulty"].upper()
    verdict = "✅ SIGNIFICANT" if r["significant"] else "⚠️  NOT SIGNIFICANT"
    stronger = d1 if r["winrate_bot1"] >= 0.5 else d2
    weaker = d2 if stronger == d1 else d1
    reason = (
        f"{stronger} is measurably stronger (p < 0.05)"
        if r["significant"]
        else f"{stronger} vs {weaker} difference may be noise (p ≥ 0.05)"
    )

    print(
        f"""
════════════════════════════════════════════
  {d1} vs {d2} — {r['n_hands']} hands
  Bot modes: {r['bot1_mode']} vs {r['bot2_mode']}
════════════════════════════════════════════
  {d1:6s} wins: {r['wins_bot1']:3d}  ({100 * r['winrate_bot1']:.1f}%)
  {d2:6s} wins: {r['wins_bot2']:3d}  ({100 * (r['wins_bot2'] / r['n_hands']):.1f}%)
  Ties:       {r['ties']:3d}  ({100 * r['ties'] / r['n_hands']:.1f}%)

  Win rate:    {100 * r['winrate_bot1']:.1f}%  [95% CI: {100 * r['ci_low']:.1f}% — {100 * r['ci_high']:.1f}%]
  Avg profit:  {r['avg_profit_bot1']:+.1f} chips/hand
  Avg actions: {r['avg_actions']:.1f} actions/hand
  Welch t-test: t={r['t_stat']:.2f}, p={r['p_value']:.4f}

  Verdict: {verdict}
           {reason}
════════════════════════════════════════════"""
    )


def generate_charts(results: Iterable[dict], output_dir: Path):
    import numpy as np
    import matplotlib.pyplot as plt

    output_dir.mkdir(parents=True, exist_ok=True)
    result_list = list(results)

    labels = [f"{r['bot1_difficulty'].title()} vs {r['bot2_difficulty'].title()}" for r in result_list]
    winrates = [100 * r["winrate_bot1"] for r in result_list]
    ci_errors = [
        [
            100 * (r["winrate_bot1"] - r["ci_low"]),
            100 * (r["ci_high"] - r["winrate_bot1"]),
        ]
        for r in result_list
    ]
    colors = ["tab:green" if r["significant"] else "tab:orange" for r in result_list]

    fig, ax = plt.subplots(figsize=(10, 6), dpi=150)
    x = np.arange(len(result_list))
    yerr = np.array(ci_errors).T if ci_errors else None
    ax.bar(x, winrates, color=colors, yerr=yerr, capsize=6)
    ax.axhline(50, color="black", linestyle="--", linewidth=1)
    ax.set_ylim(0, 100)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=10)
    ax.set_ylabel("Win Rate (%)")
    ax.set_title("Bot Win Rates (PPO Models — Real Trained)")
    fig.text(0.5, 0.93, f"n={result_list[0]['n_hands']} hands per matchup", ha="center")
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(output_dir / "winrate_bar.png")
    plt.close(fig)

    fig, axes = plt.subplots(1, max(1, len(result_list)), figsize=(6 * max(1, len(result_list)), 5), dpi=150)
    if len(result_list) == 1:
        axes = [axes]
    for axis, result in zip(axes, result_list):
        axis.hist(result["profits"], bins=30, color="steelblue", edgecolor="white")
        axis.axvline(0, color="black", linestyle="--", linewidth=1)
        axis.set_title(
            f"{result['bot1_difficulty'].upper()} vs {result['bot2_difficulty'].upper()}\np={result['p_value']:.4f}"
        )
        axis.set_xlabel("profit_bot1")
        axis.set_ylabel("Hands")
    fig.tight_layout()
    fig.savefig(output_dir / "profit_distribution.png")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(10, 6), dpi=150)
    for result in result_list:
        cumulative = np.cumsum(np.array(result["hand_outcomes"], dtype=float)) / np.arange(
            1, len(result["hand_outcomes"]) + 1
        )
        ax.plot(
            np.arange(1, len(cumulative) + 1),
            cumulative,
            label=f"{result['bot1_difficulty'].title()} vs {result['bot2_difficulty'].title()}",
        )
    ax.axhline(0.50, color="black", linestyle="--", linewidth=1)
    ax.set_ylim(0, 1)
    ax.set_xlabel("Hand Number")
    ax.set_ylabel("Cumulative Win Rate")
    ax.set_title("Cumulative Win Rate Convergence")
    ax.legend()
    fig.tight_layout()
    fig.savefig(output_dir / "cumulative_winrate.png")
    plt.close(fig)


def _matchup_key(result: dict) -> str:
    return f"{result['bot1_difficulty']}-{result['bot2_difficulty']}"


def _format_row(matchup_name: str, result: dict | None) -> str:
    if result is None:
        return f"| {matchup_name} | Not run | N/A | N/A | N/A | ⚠️ |"

    winner = result["bot1_difficulty"].title() if result["winrate_bot1"] >= 0.5 else result["bot2_difficulty"].title()
    return (
        f"| {matchup_name} | {winner} | {100 * result['winrate_bot1']:.1f}% | "
        f"[{100 * result['ci_low']:.1f}%–{100 * result['ci_high']:.1f}%] | "
        f"{result['p_value']:.4f} | {'✅' if result['significant'] else '⚠️'} |"
    )


def generate_markdown_report(all_results: Iterable[dict], medium_model, hard_model):
    report_dir = BACKEND_DIR / "reports"
    report_dir.mkdir(parents=True, exist_ok=True)

    result_list = list(all_results)
    result_map = {_matchup_key(result): result for result in result_list}

    hard_medium = result_map.get("hard-medium")
    hard_easy = result_map.get("hard-easy")
    medium_easy = result_map.get("medium-easy")

    ordering_confirmed = bool(
        hard_medium
        and hard_easy
        and medium_easy
        and hard_medium["significant"]
        and hard_easy["significant"]
        and medium_easy["significant"]
        and hard_medium["winrate_bot1"] > 0.5
        and hard_easy["winrate_bot1"] > 0.5
        and medium_easy["winrate_bot1"] > 0.5
    )

    timestamp = datetime.now()
    report_path = report_dir / f"head_to_head_{timestamp:%Y-%m-%d}.md"
    report = f"""# PokerForge — Head-to-Head Bot Evaluation
**Date:** {timestamp:%Y-%m-%d}
**Evaluation method:** PPO policy rollout in PokerEnv, {result_list[0]['n_hands'] if result_list else 0} hands per matchup
**Model verification:** Both PPO models confirmed loaded (not heuristic fallback)
- Medium PPO: {medium_model.num_timesteps:,} timesteps trained
- Hard PPO:   {hard_model.num_timesteps:,} timesteps trained

## Results

| Matchup | Winner | Win Rate | 95% CI | p-value | Significant |
|---------|--------|----------|--------|---------|-------------|
{_format_row("Hard vs Medium", hard_medium)}
{_format_row("Hard vs Easy", hard_easy)}
{_format_row("Medium vs Easy", medium_easy)}

## Difficulty Ordering
**Hard > Medium > Easy:** {'✅ CONFIRMED' if ordering_confirmed else '⚠️ NOT CONFIRMED'}

## Charts
![Win Rates](../training/results/winrate_bar.png)
![Profit Distribution](../training/results/profit_distribution.png)
![Cumulative Win Rate](../training/results/cumulative_winrate.png)
"""
    report_path.write_text(report, encoding="utf-8")
    print(f"\nMarkdown report saved to: {report_path}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--hands", type=int, default=500)
    parser.add_argument(
        "--matchup",
        choices=["all", "hard-medium", "hard-easy", "medium-easy"],
        default="all",
    )
    parser.add_argument("--no-charts", action="store_true")
    args = parser.parse_args()

    medium_model, hard_model = verify_models_or_abort()

    matchups = {
        "hard-medium": ("hard", "medium"),
        "hard-easy": ("hard", "easy"),
        "medium-easy": ("medium", "easy"),
    }

    to_run = matchups if args.matchup == "all" else {args.matchup: matchups[args.matchup]}

    all_results = []
    for _, (diff1, diff2) in to_run.items():
        result = run_matchup(diff1, diff2, args.hands)
        print_result(result)
        all_results.append(result)

    if not args.no_charts:
        generate_charts(all_results, BACKEND_DIR / "training" / "results")

    generate_markdown_report(all_results, medium_model, hard_model)

    all_significant = all(result["significant"] for result in all_results)
    sys.exit(0 if all_significant else 1)


if __name__ == "__main__":
    main()
