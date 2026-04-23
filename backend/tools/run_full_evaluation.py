from __future__ import annotations

import argparse
import logging
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from backend.evaluation.report import generate_report, print_summary
    from backend.evaluation.schema import (
        DEFAULT_HANDS_PER_MATCHUP,
        DEFAULT_MATCHUPS,
        DEFAULT_OUTPUT_DIR,
        DEFAULT_SEEDS,
    )
    from backend.evaluation.tournament import run_tournament
except ImportError:
    from evaluation.report import generate_report, print_summary
    from evaluation.schema import (
        DEFAULT_HANDS_PER_MATCHUP,
        DEFAULT_MATCHUPS,
        DEFAULT_OUTPUT_DIR,
        DEFAULT_SEEDS,
    )
    from evaluation.tournament import run_tournament


def _parse_seeds(value: str) -> list[int]:
    return [int(token.strip()) for token in value.split(",") if token.strip()]


def _quiet_runtime_logs() -> None:
    for logger_name in (
        "backend.core.game",
        "core.game",
        "backend.bots",
        "bots",
    ):
        logging.getLogger(logger_name).setLevel(logging.WARNING)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--hands", type=int, default=DEFAULT_HANDS_PER_MATCHUP)
    parser.add_argument("--seeds", type=str, default=",".join(str(seed) for seed in DEFAULT_SEEDS))
    parser.add_argument("--output-dir", type=str, default=DEFAULT_OUTPUT_DIR)
    args = parser.parse_args()

    _quiet_runtime_logs()
    seeds = _parse_seeds(args.seeds)
    results = run_tournament(DEFAULT_MATCHUPS, args.hands, seeds)
    print_summary(results)
    report_path = generate_report(results, args.output_dir)
    print(f"\nReport written to: {report_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
