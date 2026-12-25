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

`start.sh` runs the backend stack with Docker Compose from `backend/` (Compose
resolves the repository-root `docker-compose.yml`, which builds the `backend`
image and starts `db` + `backend`), then runs the Vite frontend in the foreground:
`npm install` only when `frontend/node_modules` is missing, otherwise `npm run dev`.

Ctrl+C stops the frontend and runs `docker compose down` through the EXIT trap.

The backend service inside its container starts uvicorn directly. Neither
`start.sh` nor the container runs Alembic migrations, so the schema must be at
head before the API is used. If you need to run the backend directly on the host
(no Docker), create `backend/.env` from `backend/.env.example` and run, from
`backend/`:

```bash
uv sync
uv run alembic upgrade head
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### Windows (PowerShell)

```powershell
.\start.ps1
```

`start.ps1` does not use Docker: it runs the backend directly with uv as a
background job (`uv sync`, `uv run alembic upgrade head`,
`uv run uvicorn app.main:app --reload`) and the frontend in the foreground
(`npm install` then `npm run dev`). Cleanup stops the backend job when the script
exits; Ctrl+C interrupts the foreground frontend.

### Docker Compose (backend + database only)

Run from the repository root:

```bash
docker compose up --build
```

The `backend` service builds from `backend/Dockerfile` with build context `.`
(the repository root) and waits for `db` (Postgres 16) to report healthy.
Backend: `http://localhost:8000` (health: `GET /health`). The frontend is not
containerized; run it locally with `npm install && npm run dev` from `frontend/`
with the Vite `/v1` -> `http://localhost:8000` proxy.

## Notes

- `docker-compose.yml` defines `db` (postgres:16) and `backend` services; the frontend
  is intentionally not containerized (dev-mode local via npm).
- This is scaffolding only: file paths and contents are planned and may change before
  final approval.
- Do not commit secrets; `.env` is gitignored.
