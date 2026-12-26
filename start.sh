#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

BACKEND_DIR="${ROOT_DIR}/backend"
COMPOSE_DIR="${ROOT_DIR}"
FRONTEND_DIR="${ROOT_DIR}/frontend"

FRONTEND_PID=""

cleanup() {
    local exit_code=$?

    trap - EXIT INT TERM

    echo
    echo "==> Shutting down TreatyLedger dev services..."

    # Stop frontend
    if [[ -n "${FRONTEND_PID}" ]] && kill -0 "${FRONTEND_PID}" 2>/dev/null; then
        kill "${FRONTEND_PID}" 2>/dev/null || true
        wait "${FRONTEND_PID}" 2>/dev/null || true
    fi

    # Stop backend containers
    echo "==> Stopping backend containers..."
    (
        cd "${COMPOSE_DIR}"
        docker compose down
    ) || true

    echo "==> TreatyLedger dev services stopped."

    exit "${exit_code}"
}

trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

echo "==> Starting TreatyLedger (development mode)"

# --- Backend ---
echo "==> Starting backend..."

(
    cd "${COMPOSE_DIR}"
    docker compose up --build -d
)

echo "==> Backend started."

# --- Frontend ---
echo "==> Starting frontend..."

cd "${FRONTEND_DIR}"

if [[ ! -d node_modules ]]; then
    echo "==> Installing frontend dependencies..."
    npm install
fi

echo
echo "=========================================="
echo " TreatyLedger development services"
echo "=========================================="
echo " Frontend : http://localhost:5173"
echo " Backend  : http://localhost:8000"
echo "=========================================="
echo
echo "==> Starting Vite development server..."
echo "==> Press Ctrl+C to stop all services."
echo

npm run dev &
FRONTEND_PID=$!

# Monitor frontend. If it exits, cleanup runs automatically.
wait "${FRONTEND_PID}"
