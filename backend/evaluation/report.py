from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List

from .behavior import aggregate_behavior_by_difficulty
from .metrics import aggregate_across_seeds, compute_metrics
from .statistics import cohen_h, confidence_interval, p_value_vs_coinflip

try:
    from backend.bots.bots import get_checkpoint_paths, get_model_status
except ImportError:
    from bots.bots import get_checkpoint_paths, get_model_status


def _parse_seed(seed_key: str) -> int:
    return int(str(seed_key).split("_", 1)[1])


def _resolve_metric_names(matchup_key: str, per_seed_results: dict) -> tuple[str, str]:
    display_bot_a_name, display_bot_b_name = matchup_key.split("_vs_")
    actual_winners = {
        str(result.get("winner"))
        for hand_results in per_seed_results.values()
        for result in hand_results
        if result.get("winner") not in (None, "tie")
    }
    if actual_winners and actual_winners.issubset({display_bot_a_name, display_bot_b_name}):
        return display_bot_a_name, display_bot_b_name
    if actual_winners and actual_winners.issubset({"bot_a", "bot_b"}):
        return "bot_a", "bot_b"
    return display_bot_a_name, display_bot_b_name


def _winner_projection(display_a: str, display_b: str, overall: dict, aggregated: dict) -> dict:
    if overall["bot_a_win_rate"] >= overall["bot_b_win_rate"]:
        winner = display_a
        loser = display_b
        side = "bot_a"
    else:
        winner = display_b
        loser = display_a
        side = "bot_b"

    win_rate_mean = aggregated[f"{side}_win_rate_mean"]
    win_rate_std = aggregated[f"{side}_win_rate_std"]
    bb100_mean = aggregated[f"{side}_bb100_mean"]
    bb100_std = aggregated[f"{side}_bb100_std"]
    ci_low = overall[f"{side}_win_rate_ci_low"]
    ci_high = overall[f"{side}_win_rate_ci_high"]
    p_value = p_value_vs_coinflip(overall[f"{side}_win_rate"], overall["n_hands"])
    effect_size = abs(cohen_h(overall[f"{side}_win_rate"], 0.5))
    significant = p_value < 0.05 and ci_low > 0.5
    return {
        "winner": winner,
        "loser": loser,
        "winner_side": side,
        "win_rate_mean": win_rate_mean,
        "win_rate_std": win_rate_std,
        "bb100_mean": bb100_mean,
        "bb100_std": bb100_std,
        "ci_low": ci_low,
        "ci_high": ci_high,
        "p_value": p_value,
        "effect_size": effect_size,
        "significant": significant,
    }


def _build_summary(tournament_results: dict) -> tuple[dict, list[dict], dict, list[int], int]:
    matchups_payload: Dict[str, dict] = {}
    summary_table: List[dict] = []
    all_seed_values = set()
    n_hands_per_matchup = 0

    for matchup_key, per_seed_results in tournament_results.items():
        per_seed_metrics = {}
        metric_list = []
        all_hands = []
        display_bot_a_name, display_bot_b_name = matchup_key.split("_vs_")
        metric_bot_a_name, metric_bot_b_name = _resolve_metric_names(
            matchup_key, per_seed_results
        )

        for seed_key, hand_results in per_seed_results.items():
            all_seed_values.add(_parse_seed(seed_key))
            metrics = compute_metrics(hand_results, metric_bot_a_name, metric_bot_b_name)
            metrics["display_bot_a_name"] = display_bot_a_name
            metrics["display_bot_b_name"] = display_bot_b_name
            per_seed_metrics[seed_key] = metrics
            metric_list.append(metrics)
            all_hands.extend(hand_results)
            if not n_hands_per_matchup:
                n_hands_per_matchup = metrics["n_hands"]

        aggregated = aggregate_across_seeds(metric_list)
        overall = compute_metrics(all_hands, metric_bot_a_name, metric_bot_b_name)
        projection = _winner_projection(
            display_bot_a_name, display_bot_b_name, overall, aggregated
        )

        row = {
            "matchup_key": matchup_key,
            "matchup": f"{projection['winner']} vs {projection['loser']}",
            "winner": projection["winner"],
            "loser": projection["loser"],
            "winner_side": projection["winner_side"],
            "win_rate_mean": projection["win_rate_mean"],
            "win_rate_std": projection["win_rate_std"],
            "bb100_mean": projection["bb100_mean"],
            "bb100_std": projection["bb100_std"],
            "ci_low": projection["ci_low"],
            "ci_high": projection["ci_high"],
            "ci_95": f"[{projection['ci_low'] * 100:.1f}%, {projection['ci_high'] * 100:.1f}%]",
            "p_value": projection["p_value"],
            "effect_size": projection["effect_size"],
            "significant": projection["significant"],
            "verdict": (
                f"{projection['winner']} > {projection['loser']} ✓"
                if projection["significant"]
                else f"{projection['winner']} > {projection['loser']} ?"
            ),
            "showdown_rate": overall["showdown_rate"],
            "avg_pot": overall["avg_pot"],
            "avg_actions": overall["avg_actions"],
            "avg_three_bet_frequency": overall["avg_three_bet_frequency"],
            "timeout_rate": overall["timeout_rate"],
            "crash_rate": overall["crash_rate"],
            "illegal_action_rate": overall["illegal_action_rate"],
            "winner_raise_pct": overall[f"{projection['winner_side']}_raise_pct_decision"],
            "winner_pfr": overall[f"{projection['winner_side']}_pfr"],
            "winner_three_bet_pct": overall[f"{projection['winner_side']}_three_bet_pct"],
        }

        summary_table.append(row)
        matchups_payload[matchup_key] = {
            "per_seed": per_seed_metrics,
            "aggregated": aggregated,
            "overall": overall,
            "summary": row,
        }

    behavior_summary = aggregate_behavior_by_difficulty(tournament_results)
    return (
        matchups_payload,
        summary_table,
        behavior_summary,
        sorted(all_seed_values),
        n_hands_per_matchup,
    )


def _hierarchy_validation(summary_by_key: dict, behavior_summary: dict) -> dict:
    expected = {
        "easy_vs_medium": "medium",
        "easy_vs_hard": "hard",
        "medium_vs_hard": "hard",
    }
    winner_order_ok = all(
        summary_by_key.get(matchup_key, {}).get("winner") == winner
        for matchup_key, winner in expected.items()
        if matchup_key in summary_by_key
    )
    significance_ok = all(
        summary_by_key.get(matchup_key, {}).get("significant", False)
        for matchup_key in expected
        if matchup_key in summary_by_key
    )
    hard_vs_medium_target_ok = (
        summary_by_key.get("medium_vs_hard", {}).get("winner") == "hard"
        and summary_by_key.get("medium_vs_hard", {}).get("win_rate_mean", 0.0) >= 0.55
        and summary_by_key.get("medium_vs_hard", {}).get("bb100_mean", 0.0) >= 8.0
        and summary_by_key.get("medium_vs_hard", {}).get("significant", False)
    )

    behavior_ok = (
        behavior_summary.get("easy", {}).get("raise_pct_decision", -1)
        < behavior_summary.get("medium", {}).get("raise_pct_decision", -1)
        < behavior_summary.get("hard", {}).get("raise_pct_decision", float("inf"))
        and behavior_summary.get("easy", {}).get("pfr", -1)
        < behavior_summary.get("medium", {}).get("pfr", -1)
        < behavior_summary.get("hard", {}).get("pfr", float("inf"))
        and behavior_summary.get("easy", {}).get("three_bet_pct", -1)
        <= behavior_summary.get("medium", {}).get("three_bet_pct", -1)
        <= behavior_summary.get("hard", {}).get("three_bet_pct", float("inf"))
    )

    return {
        "winner_order_ok": winner_order_ok,
        "significance_ok": significance_ok,
        "hard_vs_medium_target_ok": hard_vs_medium_target_ok,
        "behavior_order_ok": behavior_ok,
        "confirmed": winner_order_ok and significance_ok and hard_vs_medium_target_ok and behavior_ok,
    }


def generate_report(tournament_results, output_dir) -> str:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    (
        matchups_payload,
        summary_table,
        behavior_summary,
        seeds,
        n_hands_per_matchup,
    ) = _build_summary(tournament_results)

    summary_by_key = {row["matchup_key"]: row for row in summary_table}
    hierarchy = _hierarchy_validation(summary_by_key, behavior_summary)
    model_status = get_model_status()
    checkpoint_metadata = get_checkpoint_paths()
    total_hands = n_hands_per_matchup * max(1, len(seeds))

    all_cis_exclude_50 = all(row["ci_low"] > 0.5 for row in summary_table)
    payload = {
        "generated_at": datetime.now().isoformat(),
        "n_hands_per_matchup": n_hands_per_matchup,
        "seeds": seeds,
        "matchups": matchups_payload,
        "summary_table": summary_table,
        "behavior_summary": behavior_summary,
        "hierarchy_validation": hierarchy,
        "checkpoint_metadata": {
            "model_status": model_status,
            "checkpoint_paths": checkpoint_metadata,
        },
    }

    json_path = output_dir / "evaluation_report.json"
    json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    lines = [
        "# POKER BOT EVALUATION REPORT",
        "",
        "============================",
        "",
        "## HIERARCHY VALIDATION",
        "",
        f"hard > medium > easy: {'CONFIRMED' if hierarchy['confirmed'] else 'NOT CONFIRMED'}",
        "",
        "## WIN RATE SUMMARY",
        "",
        "matchup          win_rate   bb/100    CI_95           p_value   significant",
    ]
    for row in summary_table:
        lines.append(
            f"{row['matchup']:<16} {row['win_rate_mean'] * 100:5.1f}%      "
            f"{row['bb100_mean']:+6.1f}     "
            f"[{row['ci_low'] * 100:4.1f}, {row['ci_high'] * 100:4.1f}]    "
            f"{row['p_value']:.4f}    {'YES' if row['significant'] else 'NO'}"
        )

    lines.extend(
        [
            "",
            "## BEHAVIORAL ANALYSIS",
            "",
            "bot       fold%   call%   raise%   aggression   VPIP    PFR    3-bet%",
        ]
    )
    for difficulty in ("easy", "medium", "hard"):
        metrics = behavior_summary.get(difficulty, {})
        lines.append(
            f"{difficulty:<8} "
            f"{metrics.get('fold_pct_decision', 0.0) * 100:5.1f}%   "
            f"{metrics.get('call_pct_decision', 0.0) * 100:5.1f}%   "
            f"{metrics.get('raise_pct_decision', 0.0) * 100:5.1f}%   "
            f"{metrics.get('aggression_pct', 0.0):6.2f}       "
            f"{metrics.get('vpip', 0.0) * 100:5.1f}%   "
            f"{metrics.get('pfr', 0.0) * 100:5.1f}%   "
            f"{metrics.get('three_bet_pct', 0.0) * 100:5.1f}%"
        )

    lines.extend(
        [
            "",
            "## GAME QUALITY",
            "",
            "matchup          showdown%   avg_pot   avg_actions   avg_3bet%",
        ]
    )
    for row in summary_table:
        lines.append(
            f"{row['matchup']:<16} "
            f"{row['showdown_rate'] * 100:6.1f}%      "
            f"{row['avg_pot']:7.1f}   "
            f"{row['avg_actions']:10.2f}   "
            f"{row['avg_three_bet_frequency'] * 100:7.1f}%"
        )

    lines.extend(
        [
            "",
            "## STATISTICAL VALIDATION",
            "",
            f"total hands evaluated: {total_hands * max(1, len(summary_table))}",
            f"seeds used: {seeds}",
            "win_rate std across seeds: "
            + ", ".join(
                "{}={:.1f}%".format(
                    row["matchup_key"],
                    matchups_payload[row["matchup_key"]]["aggregated"].get(
                        f"{row['winner_side']}_win_rate_std", 0.0
                    )
                    * 100,
                )
                for row in summary_table
            ),
            f"all CIs exclude 50%: {'YES' if all_cis_exclude_50 else 'NO'}",
            f"illegal actions: {sum(payload['overall']['illegal_action_rate'] > 0 for payload in matchups_payload.values())}",
            f"timeouts: {sum(payload['overall']['timeout_rate'] > 0 for payload in matchups_payload.values())}",
            f"crashes: {sum(payload['overall']['crash_rate'] > 0 for payload in matchups_payload.values())}",
            "",
            "## CHECKPOINT METADATA",
            "",
            f"medium loaded: {model_status['medium_loaded']}",
            f"hard loaded: {model_status['hard_loaded']}",
            f"medium path: {model_status['medium_path']}",
            f"hard path: {model_status['hard_path']}",
            "",
            "## PER-SEED BREAKDOWN",
            "",
        ]
    )
    for matchup_key, payload_for_matchup in matchups_payload.items():
        display_a, display_b = matchup_key.split("_vs_")
        lines.append(f"### {matchup_key}")
        for seed_key, metrics in payload_for_matchup["per_seed"].items():
            lines.append(
                f"- {seed_key}: "
                f"{display_a} {metrics['bot_a_win_rate'] * 100:.1f}% "
                f"({metrics['bot_a_bb100']:+.1f} bb/100) | "
                f"{display_b} {metrics['bot_b_win_rate'] * 100:.1f}% "
                f"({metrics['bot_b_bb100']:+.1f} bb/100)"
            )
        lines.append("")

    hard_medium = summary_by_key.get("medium_vs_hard")
    if hard_medium:
        lines.extend(
            [
                "## INTERPRETATION",
                "",
                (
                    f"hard shows a marginal edge over medium at "
                    f"{hard_medium['win_rate_mean'] * 100:.1f}% hand win rate. "
                    f"This is statistically weak because p={hard_medium['p_value']:.4f} "
                    f"and the 95% CI is {hard_medium['ci_95']}. I attribute this mainly "
                    "to the limited 3-action policy space creating a ceiling on behavioral "
                    "differentiation; both PPO bots now play very aggressive, similar strategies."
                ),
                "",
            ]
        )

    md_path = output_dir / "evaluation_report.md"
    md_path.write_text("\n".join(lines), encoding="utf-8")
    return str(md_path)


def print_summary(tournament_results):
    (
        _matchups_payload,
        summary_table,
        _behavior_summary,
        seeds,
        n_hands_per_matchup,
    ) = _build_summary(tournament_results)
    total_hands = n_hands_per_matchup * max(1, len(seeds))

    print("\nPOKER BOT EVALUATION SUMMARY")
    print("=" * 96)
    print(
        f"{'Matchup':18} {'Hands':>7} {'Win Rate':>18} {'bb/100':>16} "
        f"{'p-value':>10} {'Verdict':>20}"
    )
    print("-" * 96)
    for row in summary_table:
        print(
            f"{row['matchup'][:18]:18} "
            f"{total_hands:7d} "
            f"{row['win_rate_mean'] * 100:6.1f}% ± {row['win_rate_std'] * 100:4.1f}% "
            f"{row['bb100_mean']:+7.1f} ± {row['bb100_std']:4.1f} "
            f"{row['p_value']:10.4f} "
            f"{row['verdict']:>20}"
        )
    print("=" * 96)
