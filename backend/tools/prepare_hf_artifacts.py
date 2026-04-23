from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from datetime import datetime
from pathlib import Path


BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent
DEFAULT_OUTPUT_DIR = REPO_ROOT / "dist/huggingface/pokerforge-bots"

ARTIFACTS = {
    BACKEND_DIR / "data/models/medium/ppo_medium_final.zip": "models/medium/ppo_medium_final.zip",
    BACKEND_DIR / "data/models/medium/best/best_model.zip": "models/medium/best_model.zip",
    BACKEND_DIR / "data/models/hard/ppo_hard_final.zip": "models/hard/ppo_hard_final.zip",
    BACKEND_DIR / "data/models/hard/best/best_model.zip": "models/hard/best_model.zip",
    BACKEND_DIR / "data/eval/evaluation_report.json": "reports/evaluation_report.json",
    BACKEND_DIR / "data/eval/evaluation_report.md": "reports/evaluation_report.md",
    BACKEND_DIR / "data/eval/representative_hands.json": "reports/representative_hands.json",
}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _model_card(repo_id: str, manifest: dict) -> str:
    return f"""---
license: mit
tags:
  - reinforcement-learning
  - poker
  - stable-baselines3
  - ppo
  - texas-holdem
library_name: stable-baselines3
---

# PokerForge PPO Poker Bots

This repository contains runtime artifacts for PokerForge, a full-stack AI poker
platform built around heads-up No-Limit Texas Hold'em abstractions.

## Files

- `models/medium/ppo_medium_final.zip` - PPO medium bot trained for 1M timesteps vs easy.
- `models/hard/ppo_hard_final.zip` - PPO hard bot trained for 5M timesteps vs frozen medium.
- `models/*/best_model.zip` - best checkpoints from training/evaluation callbacks.
- `reports/evaluation_report.*` - latest reproducible bot-vs-bot evaluation report.
- `reports/representative_hands.json` - replay-ready sample hand logs for the frontend dashboard.

## Runtime Contract

- Framework: Stable-Baselines3 PPO
- Observation space: `Box(18,)`
- Action space: `Discrete(3)` where `0=fold`, `1=check/call`, `2=raise`
- Expected local paths inside PokerForge:
  - `backend/data/models/medium/ppo_medium_final.zip`
  - `backend/data/models/hard/ppo_hard_final.zip`

## Evaluation Summary

The latest evaluation report is included under `reports/`. The current honest
finding is that medium and hard both beat easy, while hard only shows a marginal,
statistically weak edge over medium. This is attributed mainly to the limited
3-action abstraction creating a ceiling on behavioral differentiation.

## Reproduce In PokerForge

```bash
cd backend
python tools/download_models.py --repo-id {repo_id} --if-missing
python server.py
```

## Manifest

```json
{json.dumps(manifest, indent=2)}
```
"""


def prepare_artifacts(output_dir: Path = DEFAULT_OUTPUT_DIR, repo_id: str = "Rushisagar221/pokerforge-bots") -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    manifest = {
        "repo_id": repo_id,
        "generated_at": datetime.now().isoformat(),
        "artifacts": [],
    }

    for source, relative_target in ARTIFACTS.items():
        if not source.exists():
            print(f"Skipping missing artifact: {source}")
            continue
        target = output_dir / relative_target
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        manifest["artifacts"].append(
            {
                "path": relative_target,
                "bytes": target.stat().st_size,
                "sha256": _sha256(target),
            }
        )

    (output_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    (output_dir / "README.md").write_text(_model_card(repo_id, manifest), encoding="utf-8")
    return output_dir


def main() -> int:
    parser = argparse.ArgumentParser(description="Stage PokerForge artifacts for Hugging Face upload.")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--repo-id", default="Rushisagar221/pokerforge-bots")
    args = parser.parse_args()
    path = prepare_artifacts(output_dir=args.output_dir, repo_id=args.repo_id)
    print(f"Hugging Face artifact bundle prepared at: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
