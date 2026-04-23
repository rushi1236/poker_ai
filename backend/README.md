# PokerForge Backend

FastAPI + Socket.IO backend for the PokerForge AI poker platform. It contains
the production poker engine, Gymnasium training environment, bot wrappers,
evaluation suite, model download/publish tools, and Docker runtime support.

## Key Entry Points

| File | Purpose |
|---|---|
| [server.py](server.py) | ASGI server used by local dev and Docker |
| [core/game.py](core/game.py) | Production `PokerTable` game engine |
| [core/poker_env.py](core/poker_env.py) | Gymnasium environment for PPO training |
| [bots/bots.py](bots/bots.py) | `create_bot()` factory and PPO model loader |
| [training/train_medium.py](training/train_medium.py) | Medium PPO training script |
| [training/train_hard.py](training/train_hard.py) | Hard PPO training script |
| [evaluation/tournament.py](evaluation/tournament.py) | Bot-vs-bot tournament runner |
| [evaluation/report.py](evaluation/report.py) | JSON/Markdown evaluation report generator |

`pycfr/` is intentionally kept under `backend/` as legacy/reference material for
the planned CFR/NFSP phase.

## Setup

```bash
cd ~/poker/backend
python -m venv ~/myenv311
source ~/myenv311/bin/activate
pip install -r requirements.txt
```

For Docker, use [requirements.docker.txt](requirements.docker.txt), which pins a
CPU-only PyTorch wheel and avoids CUDA downloads.

## Models

The backend expects canonical runtime models at:

```text
data/models/medium/ppo_medium_final.zip
data/models/hard/ppo_hard_final.zip
```

They are published on Hugging Face:

```text
https://huggingface.co/Rushisagar221/pokerforge-bots
```

Verify or download them:

```bash
cd ~/poker
python backend/tools/download_models.py \
  --repo-id Rushisagar221/pokerforge-bots \
  --if-missing \
  --include-optional
```

## Run Server Locally

```bash
cd ~/poker/backend
python server.py
```

Health check:

```bash
curl http://localhost:8000/health
```

Expected response:

```json
{"status":"healthy","active_tables":0,"active_clients":0}
```

## Docker

From the repo root:

```bash
cd ~/poker
sudo docker-compose build
sudo docker-compose up
```

The backend container:

- runs `uvicorn server:asgi_app`
- mounts `backend/data/models` read-only
- mounts `backend/data/eval` read-only
- writes logs to `backend/logs`
- checks Hugging Face for missing models at startup

See [../docs/docker.md](../docs/docker.md).

## Evaluation

Full 9,000-hand evaluation:

```bash
cd ~/poker
MPLCONFIGDIR=/tmp/mpl /home/rushi/myenv311/bin/python backend/tools/run_full_evaluation.py \
  --output-dir backend/data/eval
```

Generate replay bundle for the frontend:

```bash
python backend/tools/export_eval_bundle.py
```

Important outputs:

```text
backend/data/eval/evaluation_report.json
backend/data/eval/evaluation_report.md
backend/data/eval/representative_hands.json
```

## Training

Training is manual and should not be started by Docker or tests.

Medium:

```bash
cd ~/poker/backend
python training/train_medium.py \
  --total-timesteps 1000000 \
  --save-dir data/models/medium
```

Hard:

```bash
cd ~/poker/backend
python training/train_hard.py \
  --total-timesteps 5000000 \
  --save-dir data/models/hard \
  --medium-model-path data/models/medium/ppo_medium_final.zip \
  --normalize-advantages
```

## Hugging Face Publishing

Prepare local publish bundle:

```bash
cd ~/poker
python backend/tools/prepare_hf_artifacts.py --repo-id Rushisagar221/pokerforge-bots
```

Upload:

```bash
huggingface-cli login
python backend/tools/publish_to_huggingface.py --repo-id Rushisagar221/pokerforge-bots
```

See [../docs/huggingface_publish.md](../docs/huggingface_publish.md).

## Tests

```bash
cd ~/poker
/home/rushi/myenv311/bin/python -m pytest backend/tests -q
```

Current expected result:

```text
66 passed, 2 warnings
```

The warnings are FastAPI `on_event` deprecation warnings and do not affect
runtime behavior.
