# TreatyLedger

## Overview

One-line overview: TreatyLedger is a planning document set for a reinsurance treaty and statement verifier that ingests treaty addenda and quarterly cedant statements, extracts versioned treaty rules through human-approved drafts, computes exact premiums and commissions with a deterministic engine, and reconciles statements against treaty terms.

## Problem

Reinsurers receive quarterly statements (bordereaux) from insurers (cedants) detailing premiums, claims, and commissions. Over time, treaty addenda override earlier clauses, and commissions fluctuate based on sliding-scale loss ratios. Manual reconciliation misses subtle discrepancies, leading to massive overpayments or under-accruals, and off-the-shelf LLMs fail when asked to audit statements because they silently apply superseded clauses or hallucinate sliding-scale commission math across multi-period addenda.

## MVP Pipeline

1. Ingest treaty files, EDGAR references (US SEC filings), and statement JSON.
   -- Explicitly states both exist: "Global reinsurers operating out of GIFT IFSC handle cross-border treaties; we use public EDGAR/synthetic fixtures for testing while modeling INR/paise precision for Indian cedants", so it feels intentional rather than mismatched.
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
- Multi-provider LLM client (OpenAI, Anthropic, Gemini, Kilo Code Gateway) via `create_llm_provider()` factory; `LLM_PROVIDER` env var and per-provider API keys — Accepted (ADR-001)
- pytest/ruff/mypy — Accepted (ADR-001)

## Frontend

Person E DONE: React 19 + Vite + TypeScript SPA in `frontend/` consumes the FastAPI REST contract, screens: Dashboard/ingest, Rule Management, Reconciliation Results, Exceptions & Query Drafts, Demo mode; see docs/FRONTEND.md. `tsc --noEmit`, `oxlint`, and `npm run build` all pass.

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
| frontend/ | React 19 + Vite + TypeScript SPA (Vite-created, exists in `frontend/`); Person E DONE |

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

- **Person A — ingestion DONE:** treaty/EDGAR/statement ingestion, storage with checksums and metadata, statement schemas, and synthetic fixtures; 81 tests passed (1 POSIX-only skip).
- **Person B — extraction and rule graph IMPLEMENTED:** extraction package (prompt templates, provider-agnostic LLM client, Pydantic schemas, multi-provider adapters OpenAI/Anthropic/Gemini/Kilo via `create_llm_provider()` factory) and rule graph models/lifecycle (`ExtractionDraft`, `RuleVersion`, `ClauseNode`, `AddendumNode`); migrations `0002_rule_graph` and `0003_merge_rule_graph_and_exceptions`; committed on branch `person-b-extraction-rule-graph` and merged via PR #3.
- **Person C — deterministic engine DONE:** integer-paise money utilities, version resolution with addendum precedence, commission calculation, reconciliation with citations, and the 32.5% vs 30% demo case; 25/25 `unittest` tests pass.
- **Person D — DONE:** All 9 `/v1` endpoints are live and backed by the database.
- **Person E — frontend DONE:** React 19 + Vite + TypeScript SPA with API client, data layer, screens, and components; `tsc --noEmit`, `oxlint`, and `npm run build` pass.

All 7 audit findings (E2-001 to E5-002) are fixed.

Outstanding: the sliding-scale loss-ratio commission formula needs an approved specification (see `docs/OPEN_QUESTIONS.md`). Until then such clauses reconcile as `unable_to_determine`.

Verification (2026-12-26): backend 217 passed, 2 skipped; `ruff` and `mypy` clean; `npm test` (11), `npm run lint` and `npm run build` pass.
