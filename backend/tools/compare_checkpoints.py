from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from stable_baselines3 import PPO
except Exception:
    PPO = None

try:
    from backend.bots.easy_bot import EasyBot
    from backend.bots.hard_bot import HardBot
    from backend.bots.medium_bot import MediumBot
    from backend.bots.bots import get_checkpoint_paths, load_model_from_path
    from backend.evaluation.metrics import aggregate_across_seeds, compute_metrics
    from backend.evaluation.statistics import cohen_h, p_value_vs_coinflip
    from backend.evaluation.tournament import run_matchup
except ImportError:
    from bots.easy_bot import EasyBot
    from bots.hard_bot import HardBot
    from bots.medium_bot import MediumBot
    from bots.bots import get_checkpoint_paths, load_model_from_path
    from evaluation.metrics import aggregate_across_seeds, compute_metrics
    from evaluation.statistics import cohen_h, p_value_vs_coinflip
    from evaluation.tournament import run_matchup


def _quiet_runtime_logs() -> None:
    for logger_name in (
        "backend.core.game",
        "core.game",
        "backend.bots",
        "bots",
    ):
        logging.getLogger(logger_name).setLevel(logging.WARNING)


def compare_candidate_checkpoints(
    *,
    medium_model_path: str,
    candidate_paths: dict[str, str],
    hands: int,
    seeds: list[int],
) -> dict:
    _quiet_runtime_logs()
    medium_model = load_model_from_path(medium_model_path)
    if medium_model is None:
        raise RuntimeError(f"Unable to load medium model from {medium_model_path}")

    medium_bot = MediumBot("bot_b", model=medium_model)
    candidates = {}

    for label, path in candidate_paths.items():
        model = load_model_from_path(path)
        if model is None:
            candidates[label] = {
                "path": path,
                "exists": False,
                "error": "Model could not be loaded",
            }
            continue

        per_seed_metrics = []
        all_results = []
        for seed in seeds:
            hard_bot = HardBot("bot_a", model=model)
            results = run_matchup(hard_bot, medium_bot, n_hands=hands, seed=seed)
            all_results.extend(results)
            per_seed_metrics.append(compute_metrics(results, "bot_a", "bot_b"))

        aggregated = aggregate_across_seeds(per_seed_metrics)
        overall = compute_metrics(all_results, "bot_a", "bot_b")
        candidates[label] = {
            "path": path,
            "exists": True,
            "aggregated": aggregated,
            "overall": overall,
            "p_value": p_value_vs_coinflip(overall["bot_a_win_rate"], overall["n_hands"]),
            "effect_size": abs(cohen_h(overall["bot_a_win_rate"], 0.5)),
        }

    return {"medium_model_path": medium_model_path, "hands": hands, "seeds": seeds, "candidates": candidates}


def select_best_candidate(comparison: dict) -> tuple[str | None, dict | None]:
    best_label = None
    best_payload = None
    for label, payload in comparison.get("candidates", {}).items():
        if not payload.get("exists"):
            continue
        if best_payload is None:
            best_label, best_payload = label, payload
            continue
        current = (
            payload["overall"]["bot_a_win_rate"],
            payload["overall"]["bot_a_bb100"],
            -payload["aggregated"].get("bot_a_win_rate_std", 0.0),
        )
        best = (
            best_payload["overall"]["bot_a_win_rate"],
            best_payload["overall"]["bot_a_bb100"],
            -best_payload["aggregated"].get("bot_a_win_rate_std", 0.0),
        )
        if current > best:
            best_label, best_payload = label, payload
    return best_label, best_payload


def main() -> int:
    parser = argparse.ArgumentParser()
    paths = get_checkpoint_paths()
    parser.add_argument("--medium-model-path", default=paths["medium_final"])
    parser.add_argument("--hands", type=int, default=500)
    parser.add_argument("--seeds", type=str, default="42,123,999")
    args = parser.parse_args()

    _quiet_runtime_logs()
    seeds = [int(token.strip()) for token in args.seeds.split(",") if token.strip()]
    comparison = compare_candidate_checkpoints(
        medium_model_path=args.medium_model_path,
        candidate_paths={
            "hard_final": paths["hard_final"],
            "hard_best": paths["hard_best"],
        },
        hands=args.hands,
        seeds=seeds,
    )
    best_label, best_payload = select_best_candidate(comparison)
    comparison["selected"] = {"label": best_label, "payload": best_payload}
    print(json.dumps(comparison, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
