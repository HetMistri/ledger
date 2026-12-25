# Dockerfile for TreatyLedger backend (dev/prod scaffolding)
# Recommended — pending final approval: Python 3.11-slim base image.
# NOTE: Planned scaffolding only — pyproject.toml contents are minimal and may change.

FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

# System deps: build-essential, libpq-dev for psycopg2 (planned dependency)
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential \
        libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Python dependencies and application code
# Copy the backend to /app so that "." is the project root (pyproject.toml + app/),
# which allows `uv pip install --system .` to build and install the project + deps.
COPY backend/ ./
RUN pip install uv && uv pip install --system .

EXPOSE 8000

# Planned entrypoint; adjust path once package layout is finalized
CMD ["uv", "run", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
