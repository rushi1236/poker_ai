from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from backend.bots.bots import get_checkpoint_paths
    from backend.tools.compare_checkpoints import (
        compare_candidate_checkpoints,
        select_best_candidate,
    )
except ImportError:
    from bots.bots import get_checkpoint_paths
    from tools.compare_checkpoints import (
        compare_candidate_checkpoints,
        select_best_candidate,
    )


def promote_checkpoint(source: str | Path, destination: str | Path) -> None:
    source = Path(source)
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)


def main() -> int:
    parser = argparse.ArgumentParser()
    paths = get_checkpoint_paths()
    parser.add_argument("--hands", type=int, default=500)
    parser.add_argument("--seeds", type=str, default="42,123,999")
    parser.add_argument("--medium-model-path", default=paths["medium_final"])
    parser.add_argument("--destination", default=paths["hard_final"])
    args = parser.parse_args()

    seeds = [int(token.strip()) for token in args.seeds.split(",") if token.strip()]
    comparison = compare_candidate_checkpoints(
        medium_model_path=args.medium_model_path,
        candidate_paths={"hard_final": paths["hard_final"], "hard_best": paths["hard_best"]},
        hands=args.hands,
        seeds=seeds,
    )
    best_label, best_payload = select_best_candidate(comparison)
    if best_label is None or best_payload is None:
        print("No promotable checkpoint found.")
        return 1

    promote_checkpoint(best_payload["path"], args.destination)
    print(f"Promoted {best_label} -> {args.destination}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
