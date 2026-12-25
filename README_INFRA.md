# TreatyLedger — Infrastructure

TreatyLedger is a reinsurance treaty and statement verifier. The backend and frontend are
implemented; this document describes the current infrastructure scaffolding (Docker,
dev start scripts, and configuration). It is not a substitute for the application
documentation.

Status: backend implemented (FastAPI API, ingestion, extraction/rule graph, deterministic
engine, exceptions/query drafts); frontend implemented (React 19 + Vite + TypeScript).
`pytest -q` passes 127 tests, engine `unittest` passes 25/25, and offline
`alembic upgrade head --sql` succeeds. Five B/C-dependent API endpoints return
`501 service_not_available`; the full demo run is pending B/C wiring.

Technology choices follow ADR-001 (stack, Accepted), ADR-004 (money, Accepted), and
ADR-006 (API contract, Accepted). ADR-002 (version resolution), ADR-003 (approval gate),
and ADR-005 (frontend stack) remain Proposed/pending final approval. See `docs/adr/`,
`docs/ARCHITECTURE.md`, and the binding invariants in `AGENTS.md`.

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

The repository root has `alembic.ini` with `script_location = backend/alembic`; `backend/alembic.ini` also exists with `script_location = alembic`. The `sqlalchemy.url` is a placeholder overridden at runtime by `DATABASE_URL` (see `backend/alembic/env.py`). Offline SQL generation (`alembic upgrade head --sql`) succeeds; an online PostgreSQL upgrade is pending.

## Verification (local)

```bash
cd backend
python -m pytest -q                          # 127 passed
python -m unittest discover -s tests -v      # 25/25 OK
alembic upgrade head --sql                   # offline SQL generation (with DATABASE_URL configured)
cd ../frontend
npm run build                                # tsc -b && vite build
```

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

- `docker-compose.yml` defines `db` (postgres:16-alpine) and `backend` services; the
  frontend is intentionally not containerized (dev-mode local via npm).
- The bundled Compose database uses hardcoded local credentials `postgres`/`postgres`.
  Edit `docker-compose.yml` (both `POSTGRES_PASSWORD` and the backend `DATABASE_URL`)
  for anything non-local.
- Backend code is implemented, but neither `start.sh` nor the container runs Alembic
  migrations; the schema must be at head before the API is used. Rebuild the backend
  image after backend changes (the dev scripts do not hot-reload the container; the
  compose bind mount maps `./backend` to `/app/backend`, while the container's CMD
  runs from `/app`).
- Do not commit secrets; `.env` is gitignored.
