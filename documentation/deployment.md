# Deployment & Operations Guide

## Local Development

### 1. Backend
```bash
python -m venv .venv
.venv\Scripts\activate      # Windows (or: source .venv/bin/activate)
pip install -r backend/requirements.txt email-validator
python scripts/seed_demo.py # Optional: seeds clearly labeled SYNTHETIC demo workspace
uvicorn backend.app.main:app --reload --port 8000
```

### 2. Frontend
```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. If seeded, sign in with `demo@socialpulse.io` / `DemoPassword123!`.

## Production Deployment (Docker Compose + PostgreSQL + Redis + Nginx)

```bash
cp .env.example .env
# Edit JWT_SECRET_KEY, POSTGRES_PASSWORD, and optional connector credentials in .env
docker compose up --build -d
docker compose exec backend alembic -c backend/alembic.ini upgrade head
```

Services started:
- `postgres`: PostgreSQL 16 with persistent volume & healthcheck
- `redis`: Redis 7 cache with persistent volume & healthcheck
- `backend`: FastAPI app (non-root `appuser`, port `8000`)
- `frontend`: Nginx serving compiled Vite React bundle and proxying `/api/` to `backend` (port `80`)

## Database Migrations

```bash
alembic -c backend/alembic.ini upgrade head
alembic -c backend/alembic.ini downgrade -1
```

## CI/CD

GitHub Actions (`.github/workflows/ci.yml`) spins up live PostgreSQL 16 and Redis 7 containers, runs Ruff linting, runs Alembic migrations against PostgreSQL, executes the full `pytest` suite, and runs frontend `typecheck`, `vitest`, and `vite build`.
