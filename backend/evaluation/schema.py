from __future__ import annotations

from pathlib import Path


DEFAULT_MATCHUPS = [
    ("easy", "medium"),
    ("easy", "hard"),
    ("medium", "hard"),
]
DEFAULT_SEEDS = [42, 123, 999]
DEFAULT_HANDS_PER_MATCHUP = 1000
DEFAULT_OUTPUT_DIR = "data/eval"
BIG_BLIND = 20


def checkpoint_paths(backend_dir: str | Path) -> dict:
    backend_dir = Path(backend_dir)
    return {
        "medium_final": backend_dir / "data/models/medium/ppo_medium_final.zip",
        "medium_best": backend_dir / "data/models/medium/best/best_model.zip",
        "hard_final": backend_dir / "data/models/hard/ppo_hard_final.zip",
        "hard_best": backend_dir / "data/models/hard/best/best_model.zip",
    }

