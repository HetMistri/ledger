"""TreatyLedger FastAPI application — planned scaffolding only (no business logic yet).

All tech choices: Recommended — pending final approval (see ADR-001).
"""

from fastapi import FastAPI

app = FastAPI(title="TreatyLedger", version="0.1.0")


@app.get("/")
def root():
    return {"status": "ok"}


@app.get("/health")
def health():
    return {"status": "ok"}
