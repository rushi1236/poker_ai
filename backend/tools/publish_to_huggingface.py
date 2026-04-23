from __future__ import annotations

import argparse
from pathlib import Path

from prepare_hf_artifacts import DEFAULT_OUTPUT_DIR, prepare_artifacts


def publish(repo_id: str, source_dir: Path, private: bool = False) -> None:
    try:
        from huggingface_hub import HfApi, create_repo
    except ImportError as error:
        raise SystemExit(
            "huggingface_hub is not installed. Install it locally with:\n"
            "  pip install huggingface_hub\n"
            "or upload the prepared folder with huggingface-cli."
        ) from error

    create_repo(repo_id=repo_id, repo_type="model", private=private, exist_ok=True)
    api = HfApi()
    api.upload_folder(
        repo_id=repo_id,
        repo_type="model",
        folder_path=str(source_dir),
        path_in_repo=".",
        commit_message="Upload PokerForge PPO bot artifacts",
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Prepare and upload PokerForge model artifacts to Hugging Face.")
    parser.add_argument("--repo-id", default="Rushisagar221/pokerforge-bots")
    parser.add_argument("--source-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--private", action="store_true")
    parser.add_argument("--prepare-only", action="store_true")
    args = parser.parse_args()

    source_dir = prepare_artifacts(output_dir=args.source_dir, repo_id=args.repo_id)
    if args.prepare_only:
        print(f"Prepared bundle only: {source_dir}")
        return 0

    publish(repo_id=args.repo_id, source_dir=source_dir, private=args.private)
    print(f"Published {source_dir} to https://huggingface.co/{args.repo_id}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
