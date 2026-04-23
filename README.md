# PokerForge

Full-stack AI poker platform for heads-up No-Limit Texas Hold'em: a FastAPI +
Socket.IO poker server, PPO-powered poker bots, a reproducible evaluation suite,
Docker runtime, Hugging Face model artifacts, and a Next.js demo frontend.

![PokerForge demo](demo.gif)

<div align="center">

[![Python 3.11](https://img.shields.io/badge/Python-3.11-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![Next.js](https://img.shields.io/badge/Next.js-16-000000?style=for-the-badge&logo=nextdotjs&logoColor=white)](https://nextjs.org)
[![Stable Baselines3](https://img.shields.io/badge/PPO-Stable_Baselines3-orange?style=for-the-badge)](https://stable-baselines3.readthedocs.io)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?style=for-the-badge&logo=docker&logoColor=white)](docs/docker.md)
[![Hugging Face](https://img.shields.io/badge/Models-Hugging_Face-FFD21E?style=for-the-badge)](https://huggingface.co/Rushisagar221/pokerforge-bots)

</div>

## What It Does

PokerForge lets a player sit at a live web poker table against Easy, Medium, or
Hard bots. Medium and Hard are Stable-Baselines3 PPO policies trained in a custom
Gymnasium poker environment, then evaluated in the real `PokerTable` game engine.

The project intentionally reports honest evaluation numbers. Medium and Hard both
beat Easy significantly; Hard currently shows only a marginal, statistically weak
edge over Medium. That limitation is documented and traced to the current
3-action abstraction creating a ceiling on behavioral differentiation.

## Live Routes

When running locally or through Docker:

| Route | Purpose |
|---|---|
| `http://localhost:3000` | Landing page |
| `http://localhost:3000/play` | Live playable poker table |
| `http://localhost:3000/eval` | Evaluation dashboard |
| `http://localhost:8000/health` | Backend health check |

## Evaluation Snapshot

Latest report: [backend/data/eval/evaluation_report.md](backend/data/eval/evaluation_report.md)

9,000 hands · 3 seeds · 1,000 hands per matchup

| Matchup | Win Rate | bb/100 | 95% CI | p-value | Significant |
|---|---:|---:|---|---:|---|
| medium vs easy | 71.2% | +12.6 | [69.6%, 72.8%] | 0.0000 | yes |
| hard vs easy | 71.3% | +26.6 | [69.7%, 72.9%] | 0.0000 | yes |
| hard vs medium | 51.1% | +106.1 | [49.3%, 52.9%] | 0.2212 | no |

Behavioral profile:

| Bot | Fold % | Call % | Raise % | Aggression | VPIP | PFR | 3-bet % |
|---|---:|---:|---:|---:|---:|---:|---:|
| Easy | 12.0% | 56.5% | 15.5% | 0.22 | 70.9% | 7.6% | 11.6% |
| Medium | 0.0% | 19.4% | 76.9% | 0.80 | 99.9% | 80.5% | 72.2% |
| Hard | 0.0% | 6.0% | 94.0% | 0.94 | 100.0% | 95.4% | 93.1% |

## Models

Published model repo:

```text
https://huggingface.co/Rushisagar221/pokerforge-bots
```

Runtime model contract:

| Model | Local path | Hugging Face path |
|---|---|---|
| Medium PPO | `backend/data/models/medium/ppo_medium_final.zip` | `models/medium/ppo_medium_final.zip` |
| Hard PPO | `backend/data/models/hard/ppo_hard_final.zip` | `models/hard/ppo_hard_final.zip` |

Download or verify local artifacts:

```bash
python backend/tools/download_models.py \
  --repo-id Rushisagar221/pokerforge-bots \
  --if-missing \
  --include-optional
```

Prepare and publish the model bundle:

```bash
python backend/tools/prepare_hf_artifacts.py --repo-id Rushisagar221/pokerforge-bots
python backend/tools/publish_to_huggingface.py --repo-id Rushisagar221/pokerforge-bots
```

More detail: [docs/huggingface_publish.md](docs/huggingface_publish.md)

## Quick Start With Docker

Docker is the easiest reproducible runtime after models are present locally or on
Hugging Face.

```bash
cd ~/poker
sudo docker-compose build
sudo docker-compose up
```

Then open:

```text
http://localhost:3000
```

Stop:

```bash
Ctrl+C
sudo docker-compose down
```

Notes:

- This repo supports old `docker-compose` because Kali may not ship the newer
  `docker compose` plugin.
- Backend Docker uses `backend/requirements.docker.txt` with CPU-only PyTorch to
  avoid CUDA downloads.
- Model files are mounted from `backend/data/models` and are not baked into the
  Docker image.

More detail: [docs/docker.md](docs/docker.md)

## Local Development

Terminal 1, backend:

```bash
cd ~/poker/backend
python server.py
```

Terminal 2, frontend:

```bash
cd ~/poker/frontend
npm run dev
```

Open:

```text
http://localhost:3000
```

## Evaluation Workflow

Run the full evaluation:

```bash
cd ~/poker
MPLCONFIGDIR=/tmp/mpl /home/rushi/myenv311/bin/python backend/tools/run_full_evaluation.py \
  --output-dir backend/data/eval
```

Export replay-ready hands and sync frontend assets:

```bash
python backend/tools/export_eval_bundle.py
cd frontend
npm run sync:eval
```

The `/eval` page reads:

```text
frontend/public/data/eval/evaluation_report.json
frontend/public/data/eval/representative_hands.json
```

## Training

Training is intentionally manual and not part of Docker startup.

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

Training scripts are not run automatically by tests, Docker, or the server.

## Validation

Backend tests:

```bash
cd ~/poker
/home/rushi/myenv311/bin/python -m pytest backend/tests -q
```

Frontend build:

```bash
cd ~/poker/frontend
npm run build
```

Backend health after startup:

```bash
curl http://localhost:8000/health
```

## Architecture

```text
poker/
├── backend/
│   ├── server.py                  # FastAPI + Socket.IO ASGI app
│   ├── core/
│   │   ├── game.py                # production PokerTable engine
│   │   ├── poker_env.py           # Gymnasium training env
│   │   ├── state_encoder.py       # shared observation encoders
│   │   └── action_abstraction.py  # action mapping helpers
│   ├── bots/
│   │   ├── easy_bot.py
│   │   ├── medium_bot.py
│   │   ├── hard_bot.py
│   │   └── bots.py                # model loading + create_bot()
│   ├── training/
│   ├── evaluation/
│   ├── tools/
│   └── data/
├── frontend/
│   ├── pages/
│   │   ├── index.tsx
│   │   ├── play.tsx
│   │   └── eval.tsx
│   ├── components/
│   └── public/data/eval/
├── docs/
├── specs/
└── docker-compose.yml
```

## Documentation

| Document | Purpose |
|---|---|
| [backend/README.md](backend/README.md) | Backend setup, models, tests, training, evaluation |
| [frontend/README.md](frontend/README.md) | Frontend setup, pages, evaluation dashboard |
| [docs/docker.md](docs/docker.md) | Docker runtime details |
| [docs/huggingface_publish.md](docs/huggingface_publish.md) | Hugging Face model publishing |
| [specs/game_and_env.yaml](specs/game_and_env.yaml) | Game and environment implementation spec |
| [specs/bots.yaml](specs/bots.yaml) | Bot and evaluation spec |
| [specs/frontend.yaml](specs/frontend.yaml) | Frontend dashboard spec |

## Known Limitations

- Current PPO policies use a 3-action abstraction: fold, call/check, raise.
- Hard vs Medium is not statistically significant yet.
- Full NFSP/CFR-style unexploitable training is planned future work, not part of
  the current runtime.

## Author

Built by [Rushi Sagar](https://www.linkedin.com/in/rushi-sagar-873b4b251/).

Links:

- [Hugging Face](https://huggingface.co/Rushisagar221)
- [Model repo](https://huggingface.co/Rushisagar221/pokerforge-bots)
- [X](https://x.com/Rushi_Sagar221)
- [Reddit](https://reddit.com/user/wolf_sage_221)
