# Publishing PokerForge Models To Hugging Face

Target Hugging Face account:

```text
Rushisagar221
```

Recommended model repo:

```text
Rushisagar221/pokerforge-bots
```

## What Gets Published

Only canonical runtime artifacts should be uploaded:

```text
models/medium/ppo_medium_final.zip
models/medium/best_model.zip
models/hard/ppo_hard_final.zip
models/hard/best_model.zip
reports/evaluation_report.json
reports/evaluation_report.md
reports/representative_hands.json
manifest.json
README.md
```

Do not upload all intermediate checkpoints unless you intentionally create a
separate experiment archive. Runtime users only need the final/best models.

## Prepare Bundle Locally

From repo root:

```bash
python backend/tools/prepare_hf_artifacts.py --repo-id Rushisagar221/pokerforge-bots
```

This writes:

```text
dist/huggingface/pokerforge-bots/
```

Inspect it before upload:

```bash
tree dist/huggingface/pokerforge-bots -L 4
```

## Publish With Python Script

Install the Hugging Face client locally if needed:

```bash
pip install huggingface_hub
```

Login:

```bash
huggingface-cli login
```

Upload:

```bash
python backend/tools/publish_to_huggingface.py --repo-id Rushisagar221/pokerforge-bots
```

Use `--private` if you want the repo private:

```bash
python backend/tools/publish_to_huggingface.py --repo-id Rushisagar221/pokerforge-bots --private
```

## Publish With CLI Instead

If you prefer the CLI:

```bash
python backend/tools/publish_to_huggingface.py --prepare-only
huggingface-cli upload Rushisagar221/pokerforge-bots dist/huggingface/pokerforge-bots .
```

## Download Back Into The App

After publishing, verify download:

```bash
python backend/tools/download_models.py --repo-id Rushisagar221/pokerforge-bots --if-missing --include-optional
```

If the repo is private:

```bash
export HF_TOKEN=<your-token>
python backend/tools/download_models.py --repo-id Rushisagar221/pokerforge-bots --if-missing --include-optional
```

## Honest Model Card Framing

The generated Hugging Face README states the important evaluation reality:

- medium and hard both beat easy
- hard has only a marginal, statistically weak edge over medium
- the likely limitation is the current 3-action policy abstraction

That framing is stronger and safer than overstating the hard bot.
