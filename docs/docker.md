# PokerForge Docker Runtime

PokerForge runs as two containers:

- `backend`: FastAPI + Socket.IO poker server on port `8000`
- `frontend`: Next.js app on port `3000`

The local Docker setup mounts the canonical model and evaluation artifact folders
from your machine, so the working local setup stays unchanged.

## Build And Run

From the repo root:

```bash
docker compose build
docker compose up
```

Open:

```text
http://localhost:3000
http://localhost:3000/play
http://localhost:3000/eval
```

Backend health:

```bash
curl http://localhost:8000/health
```

## Model Paths

The backend expects:

```text
backend/data/models/medium/ppo_medium_final.zip
backend/data/models/hard/ppo_hard_final.zip
```

The root `docker-compose.yml` mounts:

```yaml
./backend/data/models:/app/backend/data/models:ro
./backend/data/eval:/app/backend/data/eval:ro
./backend/logs:/app/backend/logs
```

So models are not baked into Docker image layers.

## Hugging Face Fallback

The backend image includes:

```bash
python tools/download_models.py --if-missing --allow-skip
```

At startup, this checks for missing canonical models and can download them from:

```text
Rushisagar221/pokerforge-bots
```

For a deployment where models are required, set:

```yaml
POKERFORGE_REQUIRE_MODELS: "1"
HF_MODEL_REPO: Rushisagar221/pokerforge-bots
HF_TOKEN: <token-if-private>
```

## Development Without Docker

Your existing local workflow remains valid:

```bash
cd backend
python server.py
```

```bash
cd frontend
npm run dev
```

## Validation Commands

```bash
docker compose config
python3 -m py_compile backend/tools/download_models.py backend/tools/prepare_hf_artifacts.py backend/tools/publish_to_huggingface.py
cd frontend && npm run build
```
