from __future__ import annotations

import argparse
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path


BACKEND_DIR = Path(__file__).resolve().parents[1]
DEFAULT_REPO = os.environ.get("HF_MODEL_REPO", "Rushisagar221/pokerforge-bots")
DEFAULT_REVISION = os.environ.get("HF_MODEL_REVISION", "main")

MODEL_FILES = {
    "models/medium/ppo_medium_final.zip": BACKEND_DIR / "data/models/medium/ppo_medium_final.zip",
    "models/hard/ppo_hard_final.zip": BACKEND_DIR / "data/models/hard/ppo_hard_final.zip",
}

OPTIONAL_FILES = {
    "models/medium/best_model.zip": BACKEND_DIR / "data/models/medium/best/best_model.zip",
    "models/hard/best_model.zip": BACKEND_DIR / "data/models/hard/best/best_model.zip",
    "reports/evaluation_report.json": BACKEND_DIR / "data/eval/evaluation_report.json",
    "reports/evaluation_report.md": BACKEND_DIR / "data/eval/evaluation_report.md",
    "reports/representative_hands.json": BACKEND_DIR / "data/eval/representative_hands.json",
}


def _hf_url(repo_id: str, remote_path: str, revision: str) -> str:
    return f"https://huggingface.co/{repo_id}/resolve/{revision}/{remote_path}"


def _download(url: str, destination: Path, token: str | None = None) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(url)
    if token:
        request.add_header("Authorization", f"Bearer {token}")

    tmp_path = destination.with_suffix(destination.suffix + ".tmp")
    with urllib.request.urlopen(request, timeout=60) as response:
        tmp_path.write_bytes(response.read())
    tmp_path.replace(destination)


def download_artifacts(
    *,
    repo_id: str = DEFAULT_REPO,
    revision: str = DEFAULT_REVISION,
    include_optional: bool = False,
    if_missing: bool = False,
    allow_skip: bool = False,
    token: str | None = None,
) -> int:
    files = dict(MODEL_FILES)
    if include_optional:
        files.update(OPTIONAL_FILES)

    failures: list[str] = []
    for remote_path, local_path in files.items():
        if if_missing and local_path.exists():
            print(f"Already present: {local_path}")
            continue

        url = _hf_url(repo_id, remote_path, revision)
        try:
            print(f"Downloading {remote_path} -> {local_path}")
            _download(url, local_path, token=token)
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError) as error:
            message = f"{remote_path}: {error}"
            failures.append(message)
            print(f"WARNING: failed to download {message}", file=sys.stderr)

    missing_required = [
        str(path)
        for path in MODEL_FILES.values()
        if not path.exists()
    ]
    if missing_required:
        print("Required model files are missing:", file=sys.stderr)
        for path in missing_required:
            print(f"  - {path}", file=sys.stderr)
        return 0 if allow_skip else 1

    if failures and not allow_skip:
        return 1
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Download PokerForge model artifacts from Hugging Face.")
    parser.add_argument("--repo-id", default=DEFAULT_REPO)
    parser.add_argument("--revision", default=DEFAULT_REVISION)
    parser.add_argument("--include-optional", action="store_true")
    parser.add_argument("--if-missing", action="store_true")
    parser.add_argument("--allow-skip", action="store_true")
    parser.add_argument("--token", default=os.environ.get("HF_TOKEN"))
    args = parser.parse_args()

    require_models = os.environ.get("POKERFORGE_REQUIRE_MODELS", "0") == "1"
    return download_artifacts(
        repo_id=args.repo_id,
        revision=args.revision,
        include_optional=args.include_optional,
        if_missing=args.if_missing,
        allow_skip=args.allow_skip and not require_models,
        token=args.token,
    )


if __name__ == "__main__":
    raise SystemExit(main())
