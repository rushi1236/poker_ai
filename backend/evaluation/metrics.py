from __future__ import annotations

from statistics import mean, pstdev

from .behavior import compute_behavior_metrics
from .statistics import cohen_h, confidence_interval, p_value_vs_coinflip


BIG_BLIND = 20


def compute_metrics(hand_results, bot_a_name, bot_b_name) -> dict:
    n_hands = len(hand_results)
    if n_hands == 0:
        return {
            "n_hands": 0,
            "bot_a_name": bot_a_name,
            "bot_b_name": bot_b_name,
            "bot_a_win_rate": 0.0,
            "bot_b_win_rate": 0.0,
            "bot_a_bb100": 0.0,
            "bot_b_bb100": 0.0,
            "bot_a_total_profit": 0,
            "bot_b_total_profit": 0,
            "avg_pot": 0.0,
            "avg_actions": 0.0,
            "showdown_rate": 0.0,
            "bot_a_win_rate_ci_low": 0.0,
            "bot_a_win_rate_ci_high": 0.0,
            "bot_b_win_rate_ci_low": 0.0,
            "bot_b_win_rate_ci_high": 0.0,
            "p_value": 1.0,
            "effect_size": 0.0,
            "significant": False,
            "illegal_action_rate": 0.0,
            "timeout_rate": 0.0,
            "crash_rate": 0.0,
            "avg_three_bet_frequency": 0.0,
        }

    bot_a_wins = 0.0
    bot_b_wins = 0.0
    bot_a_total_profit = 0
    bot_b_total_profit = 0
    pots = []
    actions = []
    showdowns = 0
    timed_out = 0
    crashed = 0
    illegal_actions = 0

    for result in hand_results:
        winner = result.get("winner")
        if winner == bot_a_name:
            bot_a_wins += 1.0
        elif winner == bot_b_name:
            bot_b_wins += 1.0
        else:
            bot_a_wins += 0.5
            bot_b_wins += 0.5

        bot_a_total_profit += int(result.get("bot_a_profit", 0) or 0)
        bot_b_total_profit += int(result.get("bot_b_profit", 0) or 0)
        pots.append(int(result.get("pot", 0) or 0))
        actions.append(int(result.get("n_actions", 0) or 0))
        if result.get("went_to_showdown", False):
            showdowns += 1
        if result.get("timed_out", False):
            timed_out += 1
        if result.get("crashed", False):
            crashed += 1
        illegal_actions += int(result.get("illegal_action_count", 0) or 0)

    bot_a_win_rate = bot_a_wins / n_hands
    bot_b_win_rate = bot_b_wins / n_hands
    bot_a_ci_low, bot_a_ci_high = confidence_interval(bot_a_win_rate, n_hands)
    bot_b_ci_low, bot_b_ci_high = confidence_interval(bot_b_win_rate, n_hands)

    big_blinds = [
        int(result.get("big_blind", BIG_BLIND) or BIG_BLIND)
        for result in hand_results
    ]
    big_blind = mean(big_blinds) if big_blinds else BIG_BLIND
    bot_a_profit_per_hand = bot_a_total_profit / n_hands
    bot_b_profit_per_hand = bot_b_total_profit / n_hands
    bot_a_bb100 = bot_a_profit_per_hand * (100 / big_blind)
    bot_b_bb100 = bot_b_profit_per_hand * (100 / big_blind)
    zero_sum_delta = bot_a_total_profit + bot_b_total_profit
    if bot_a_total_profit > bot_b_total_profit:
        profit_leader_side = "bot_a"
        profit_leader_name = bot_a_name
        profit_leader_bb100 = bot_a_bb100
    elif bot_b_total_profit > bot_a_total_profit:
        profit_leader_side = "bot_b"
        profit_leader_name = bot_b_name
        profit_leader_bb100 = bot_b_bb100
    else:
        profit_leader_side = "tie"
        profit_leader_name = "tie"
        profit_leader_bb100 = 0.0
    bot_a_behavior = compute_behavior_metrics(hand_results, "bot_a")
    bot_b_behavior = compute_behavior_metrics(hand_results, "bot_b")
    total_decisions = bot_a_behavior["decision_count"] + bot_b_behavior["decision_count"]

    metrics = {
        "n_hands": n_hands,
        "bot_a_name": bot_a_name,
        "bot_b_name": bot_b_name,
        "bot_a_win_rate": bot_a_win_rate,
        "bot_b_win_rate": bot_b_win_rate,
        "bot_a_bb100": bot_a_bb100,
        "bot_b_bb100": bot_b_bb100,
        "bot_a_total_profit": bot_a_total_profit,
        "bot_b_total_profit": bot_b_total_profit,
        "bot_a_profit_per_hand": bot_a_profit_per_hand,
        "bot_b_profit_per_hand": bot_b_profit_per_hand,
        "zero_sum_delta": zero_sum_delta,
        "zero_sum_ok": zero_sum_delta == 0,
        "profit_leader_side": profit_leader_side,
        "profit_leader_name": profit_leader_name,
        "profit_leader_bb100": profit_leader_bb100,
        "avg_pot": mean(pots) if pots else 0.0,
        "avg_actions": mean(actions) if actions else 0.0,
        "showdown_rate": showdowns / n_hands,
        "bot_a_win_rate_ci_low": bot_a_ci_low,
        "bot_a_win_rate_ci_high": bot_a_ci_high,
        "bot_b_win_rate_ci_low": bot_b_ci_low,
        "bot_b_win_rate_ci_high": bot_b_ci_high,
        "p_value": p_value_vs_coinflip(bot_a_win_rate, n_hands),
        "effect_size": abs(cohen_h(bot_a_win_rate, 0.5)),
        "significant": p_value_vs_coinflip(bot_a_win_rate, n_hands) < 0.05,
        "illegal_action_rate": illegal_actions / max(total_decisions, 1),
        "timeout_rate": timed_out / n_hands,
        "crash_rate": crashed / n_hands,
        "avg_three_bet_frequency": mean(
            [bot_a_behavior["three_bet_pct"], bot_b_behavior["three_bet_pct"]]
        ),
    }
    for prefix, behavior in (("bot_a", bot_a_behavior), ("bot_b", bot_b_behavior)):
        for key, value in behavior.items():
            metrics[f"{prefix}_{key}"] = value
    return metrics


def aggregate_across_seeds(per_seed_metrics) -> dict:
    per_seed_metrics = list(per_seed_metrics)
    if not per_seed_metrics:
        return {
            "bot_a_win_rate_mean": 0.0,
            "bot_a_win_rate_std": 0.0,
            "bot_a_bb100_mean": 0.0,
            "bot_a_bb100_std": 0.0,
            "bot_b_win_rate_mean": 0.0,
            "bot_b_win_rate_std": 0.0,
            "bot_b_bb100_mean": 0.0,
            "bot_b_bb100_std": 0.0,
            "n_seeds": 0,
            "n_hands_per_seed": 0,
        }

    aggregated = {}
    numeric_fields = {
        key
        for key, value in per_seed_metrics[0].items()
        if isinstance(value, (int, float))
        and not isinstance(value, bool)
        and key != "n_hands"
    }

    for field in numeric_fields:
        values = [float(metric[field]) for metric in per_seed_metrics]
        aggregated[f"{field}_mean"] = mean(values)
        aggregated[f"{field}_std"] = pstdev(values) if len(values) > 1 else 0.0

    aggregated["n_seeds"] = len(per_seed_metrics)
    aggregated["n_hands_per_seed"] = int(per_seed_metrics[0]["n_hands"])
    return aggregated
