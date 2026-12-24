# ADR-001: Stack

## Status

Proposed — pending final approval

## Context

TreatyLedger is a greenfield reinsurance treaty and statement verifier. The system must support LLM-based extraction of treaty clauses and addenda into versioned, human-approved rule drafts, a deterministic engine that computes exact premiums and commissions from the active rule graph, and a set of REST endpoints for treaties, statements, extractions, approvals, activation, reconciliation, exceptions, and query drafts. Off-the-shelf LLMs fail when asked to audit statements because they silently apply superseded clauses or hallucinate sliding-scale commission math across multi-period addenda. All technology choices are recommendations; final approval is still required.

## Decision

Final approval. Chosen stack:

- Python 3.12
- FastAPI
- PostgreSQL
- SQLAlchemy 2.x + Alembic
- LangChain-style provider-agnostic structured-output LLM client
- pytest/ruff/mypy
- Vite/REACT

## Consequences

- Python 3.12 keeps the runtime modern while remaining broadly available.
- FastAPI provides the planned REST surface without extra framework machinery.
- PostgreSQL plus SQLAlchemy 2.x + Alembic provides a relational store and migration workflow.
- A provider-agnostic structured-output LLM client keeps the extraction step decoupled from any single vendor.
- pytest/ruff/mypy provide the planned test, lint, and type-check workflow.

## Alternatives

| Approach | Latency | Complexity | Maintainability | Migration Risk | Verdict |
| --- | --- | --- | --- | --- | --- |
| Node/TypeScript stack | Low | Medium | Medium | Medium | ❌ Rejected |
| Direct provider SDKs | Low | High | Low | Medium | ❌ Rejected |
| SQLite | Low | Low | Low | Low | ❌ Rejected |
| Local LLM | High | High | Low | Medium | ❌ Rejected |
