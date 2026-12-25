# TreatyLedger — Infrastructure (planned scaffolding only)

TreatyLedger is a greenfield reinsurance treaty and statement verifier. This directory
contains planned infra scaffolding (Docker, dev start scripts, a Vite-created frontend,
and backend stubs). No business logic exists yet.

All technology choices are **Recommended — pending final approval** (see ADR-001..005,
AGENTS.md binding invariants).

## Ports

| Service | Port |
|---------|------|
| Backend (FastAPI/uvicorn) | 8000 |
| Frontend (Vite dev server) | 5173 |
| PostgreSQL | 5432 |

## Env vars

Backend (`backend/.env`, create from `backend/.env.example` before first run):

- `DATABASE_URL` — e.g. `postgresql+psycopg2://postgres:postgres@localhost:5432/treatyledger`
- `API_V1_STR` — `/v1`
- `PROJECT_NAME` — `TreatyLedger`

Frontend (`frontend/.env`, create from `frontend/.env.example` which already exists):

- `VITE_API_BASE_URL=http://localhost:8000/v1`

## Alembic Configuration
alembic.ini exists at the repository root with script_location = backend/alembic. The sqlalchemy.url is a placeholder overridden at runtime by DATABASE_URL (see backend/alembic/env.py).

## How to run (dev mode)

### Unix (macOS / Linux)

```bash
chmod +x start.sh
./start.sh
```

Runs the backend in the background (`uv sync`, `uv run alembic upgrade head`,
`uv run uvicorn app.main:app --reload`) and the Vite frontend in the foreground.
Ctrl+C stops both via the EXIT trap.

### Windows (PowerShell)

```powershell
.\start.ps1
```

Backend runs as a background job; the frontend runs in the foreground. Press any key
to stop both jobs.

### Docker Compose (backend + database only)

```bash
docker compose up --build
```

The `backend` service builds from `backend/Dockerfile` with build context `.` (root).
Backend: `http://localhost:8000` (health: `GET /health`). The `backend` service builds
from `backend/Dockerfile` with build context `.` (see `docker-compose.yml`). Frontend runs
locally via `npm install && npm run dev` with the Vite `/v1` -> `http://localhost:8000` proxy.

## Notes

- `docker-compose.yml` defines `db` (postgres:15) and `backend` services; the frontend
  is intentionally not containerized (dev-mode local via npm).
- This is scaffolding only: file paths and contents are planned and may change before
  final approval.
- Do not commit secrets; `.env` is gitignored.
