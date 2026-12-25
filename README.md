# TreatyLedger

## Overview

One-line overview: TreatyLedger is a planning document set for a reinsurance treaty and statement verifier that ingests treaty addenda and quarterly cedant statements, extracts versioned treaty rules through human-approved drafts, computes exact premiums and commissions with a deterministic engine, and reconciles statements against treaty terms.

## Problem

Reinsurers receive quarterly statements (bordereaux) from insurers (cedants) detailing premiums, claims, and commissions. Over time, treaty addenda override earlier clauses, and commissions fluctuate based on sliding-scale loss ratios. Manual reconciliation misses subtle discrepancies, leading to massive overpayments or under-accruals, and off-the-shelf LLMs fail when asked to audit statements because they silently apply superseded clauses or hallucinate sliding-scale commission math across multi-period addenda.

## MVP Pipeline

1. Ingest treaty files, EDGAR references, and statement JSON.
2. LLM extracts treaty clauses and addenda into versioned extraction drafts, which are human-approved before promotion.
3. Deterministic engine computes exact premiums and commissions from the active rule graph.
4. Exception agent flags discrepancies and drafts a formal query to the cedant.

## Demo Moment

A cedant statement applies a 32.5% commission (325,000,000 paise) on a premium of 1,000,000,000 paise (10,000,000 INR; see the INR/paise convention in ADR-004), while the active addendum plus loss ratio dictates 30% (300,000,000 paise). The engine catches the 25,000,000 paise (250,000 INR) overcharge (2.5% of the premium) and cites the exact overriding clause/addendum.

## Tech Stack

- Python >=3.12 — Accepted (ADR-001)
- FastAPI — Accepted (ADR-001)
- PostgreSQL — Accepted (ADR-001)
- SQLAlchemy 2.x + Alembic — Accepted (ADR-001)
- LangChain-style provider-agnostic structured-output LLM client — Accepted (ADR-001)
- pytest/ruff/mypy — Accepted (ADR-001)

## Frontend

The frontend is a React 19 + Vite + TypeScript SPA in `frontend/` (Recommended — pending final approval), consumes the FastAPI REST contract, screens: Dashboard/ingest, Rule Management, Reconciliation Results, Exceptions & Query Drafts, Demo mode; see docs/FRONTEND.md.

## Repository Layout

| Path | Purpose |
| --- | --- |
| README.md | Project overview and documentation index |
| docs/ | Planning documents |
| docs/adr/ | Architecture decision records |
| docs/ARCHITECTURE.md | System architecture |
| docs/IMPLEMENTATION_PLAN.md | Phased implementation plan |
| docs/TODOS.md | Ownership and task assignments |
| docs/OPEN_QUESTIONS.md | Open questions |
| docs/adr/ADR-001-stack.md | ADR: stack |
| docs/adr/ADR-002-version-resolution.md | ADR: version resolution |
| docs/adr/ADR-003-approval-gate.md | ADR: approval gate |
| docs/adr/ADR-004-money-paise.md | ADR: money |
| docs/FRONTEND.md | Frontend integration plan |
| docs/adr/ADR-005-frontend-stack.md | ADR: frontend stack |
| frontend/ | React 19 + Vite + TypeScript SPA (Vite-created, exists in `frontend/`); Recommended — pending final approval |

## Getting Started

Prerequisites: Python 3.12, PostgreSQL, Node.js 20+, and npm.

Install dependencies and start the backend and frontend:
Backend:
- uv sync
- uv run alembic upgrade head
- uv run pytest

Frontend (run from `frontend/`):
- npm install
- npm run dev
- npm run build
- npx tsc (type checks)

Or start both services via `./start.sh` (Unix) or `.\start.ps1` (Windows).

## Documentation Index

| Document | Link |
| --- | --- |
| Architecture | [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) |
| Implementation Plan | [docs/IMPLEMENTATION_PLAN.md](docs/IMPLEMENTATION_PLAN.md) |
| Todos | [docs/TODOS.md](docs/TODOS.md) |
| Open Questions | [docs/OPEN_QUESTIONS.md](docs/OPEN_QUESTIONS.md) |
| Frontend | [docs/FRONTEND.md](docs/FRONTEND.md) |
| ADR-001 Stack | [docs/adr/ADR-001-stack.md](docs/adr/ADR-001-stack.md) |
| ADR-002 Version Resolution | [docs/adr/ADR-002-version-resolution.md](docs/adr/ADR-002-version-resolution.md) |
| ADR-003 Approval Gate | [docs/adr/ADR-003-approval-gate.md](docs/adr/ADR-003-approval-gate.md) |
| ADR-004 Money | [docs/adr/ADR-004-money-paise.md](docs/adr/ADR-004-money-paise.md) |
| ADR-005 Frontend Stack | [docs/adr/ADR-005-frontend-stack.md](docs/adr/ADR-005-frontend-stack.md) |
| ADR-006 API Contract | [docs/adr/ADR-006-api-contract.md](docs/adr/ADR-006-api-contract.md) |

## Status

Current implemented state (2026-12-25):

- **Person A — ingestion complete:** treaty/EDGAR/statement ingestion, storage with checksums and metadata, statement schemas, and synthetic fixtures; 81 tests passed (1 POSIX-only skip).
- **Person B — extraction and rule graph complete:** extraction package (prompt templates, provider-agnostic LLM client, Pydantic schemas) and rule graph models/lifecycle (`ExtractionDraft`, `RuleVersion`, `ClauseNode`, `AddendumNode`); migrations `0002_rule_graph` and `0003_merge_rule_graph_and_exceptions`; committed on branch `person-b-extraction-rule-graph` and merged via PR #3.
- **Person C — deterministic engine complete:** integer-paise money utilities, version resolution with addendum precedence, commission calculation, reconciliation with citations, and the 32.5% vs 30% demo case; 25/25 `unittest` tests pass.
- **Person D — foundation/schema, API surface, and exceptions/query drafts implemented:** Phase 1 schema/migrations complete; FastAPI exposes 9 `/v1` endpoints; exception/query-draft service and migration implemented. All 9 endpoints are now functional (5 B/C-dependent endpoints wired to merged B/C services instead of returning `501`); the full end-to-end demo run is complete (ingest → extract → approve → activate → reconcile → exception/query draft).
- **Person E — frontend complete:** React 19 + Vite + TypeScript SPA with API client, data layer, screens, and components; `tsc --noEmit`, `oxlint`, and `npm run build` pass.

Verification on the current merged tree: `pytest -q` passes 127 tests; `python -m unittest discover -s tests` passes 25/25; offline `alembic upgrade head --sql` succeeds; `npm run build` and `tsc --noEmit` pass; `compileall` passes. Outstanding: the five B/C-dependent endpoints return `501`, the full demo run awaits B/C wiring, a pre-existing `I001` lint remains in `backend/app/rules/models.py` (ruff reports 21 errors and mypy 4 diagnostics overall), there is a coverage gap for `app.rules.models` (no functional test imports it directly), and full async migration for `app/extraction/service.py` and `app/rules/service.py` is deferred. The sliding-scale loss-ratio commission formula remains TBD per `docs/OPEN_QUESTIONS.md`.
