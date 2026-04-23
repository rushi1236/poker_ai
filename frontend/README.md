# PokerForge Frontend

Next.js 16 + Tailwind frontend for PokerForge. It provides the landing page,
live poker table, and interview-ready evaluation dashboard.

## Pages

| Route | Purpose |
|---|---|
| `/` | Landing page with primary navigation |
| `/play` | Live Socket.IO poker table against Easy, Medium, or Hard bots |
| `/eval` | Static evaluation dashboard using exported backend reports |

The frontend expects the backend Socket.IO server at:

```text
http://localhost:8000
```

## Local Development

Terminal 1, backend:

```bash
cd ~/poker/backend
python server.py
```

Terminal 2, frontend:

```bash
cd ~/poker/frontend
npm install
npm run dev
```

Open:

```text
http://localhost:3000
```

## Evaluation Dashboard

The `/eval` page is static and reads from:

```text
public/data/eval/evaluation_report.json
public/data/eval/representative_hands.json
```

Refresh those files from backend output:

```bash
cd ~/poker
python backend/tools/export_eval_bundle.py
cd frontend
npm run sync:eval
```

Then verify the production bundle:

```bash
npm run build
```

## Docker

From the repo root:

```bash
cd ~/poker
sudo docker-compose build
sudo docker-compose up
```

Frontend container behavior:

- builds with `node:20-alpine`
- serves with `next start -p 3000`
- uses `NEXT_PUBLIC_BACKEND_URL=http://localhost:8000`
- exposes `http://localhost:3000`

The Docker setup is documented in [../docs/docker.md](../docs/docker.md).

## Scripts

| Command | Purpose |
|---|---|
| `npm run dev` | Start local Next.js dev server |
| `npm run build` | Build production frontend |
| `npm run start` | Serve production build on port 3000 |
| `npm run sync:eval` | Copy backend evaluation artifacts into `public/data/eval/` |

## Backend Contract

The live table uses the server-authoritative WebSocket contract in
[../backend/server.py](../backend/server.py). The frontend listens for table
state, hole-card, and action-update events, while all game rules and bot actions
remain enforced by the backend.

## Current Validation

The frontend production build has been validated with:

```bash
cd ~/poker/frontend
npm run build
```

The full app has also been validated through Docker at:

```text
http://localhost:3000
http://localhost:3000/play
http://localhost:3000/eval
```
