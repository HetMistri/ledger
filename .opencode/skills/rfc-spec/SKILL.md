---
name: rfc-spec
description: Template and checklist for writing Architecture Decision Records (ADRs) and technical RFCs for Twodots
---

# RFC/ADR Skill — Twodots

## When to Use
- New feature requiring schema/API changes
- Architectural decisions with trade-offs
- Migration strategies
- Technology choices

## RFC Template (Mandatory Sections)

### 1. Problem & Constraints
```
## Problem
<2-3 sentences: what user/business problem this solves>

## Constraints
### Hard (Non-Negotiable)
- Security: <e.g., CV privacy, Razorpay signature verification>
- Privacy: <e.g., no email/phone in candidate list>
- Financial: <e.g., integer paise, INR, transaction atomicity>
- Compliance: <e.g., data retention OQ-013>

### Soft (Preferences)
- Timeline: <e.g., 2 sprints>
- Team familiarity: <e.g., Django/React patterns>
- Technical debt: <e.g., avoid new service>
```

### 2. System Design & Data/API Contracts
```
## Data Models
### New Models
<Exact Django model code with fields, indexes, constraints>

### Modified Models
<Field additions/changes with migration strategy>

## API Contracts
### Endpoint: <METHOD /path/>
**Request**:
```json
{ "field": "type", "required": true }
```
**Response (200)**:
```json
{ "field": "type" }
```
**Errors**: 400, 401, 403, 404, 409, 422

## Async Contracts (Celery)
### Task: <task_name>
**Signature**: `task(arg1: type, arg2: type) -> result_type`
**Retry**: `autoretry_for=(Exception,), retry_backoff=60, retry_kwargs={'max_retries': 3}`
**Idempotency**: <key or natural idempotency>

## Permissions
| Endpoint | Roles | Object Check |
|---|---|---|
| GET /api/... | EMPLOYER, SUPERADMIN | Entitlement.exists() |
```

### 3. Trade-offs & Rejected Alternatives
```
| Approach | Latency | Complexity | Maintainability | Migration Risk | Verdict |
|---|---|---|---|---|---|
| A: <description> | Low | Medium | High | Low | ✅ Chosen |
| B: <description> | Medium | Low | Medium | High | ❌ Rejected |
```

### 4. Phased Implementation Plan
```
| Phase | Files | Verification |
|---|---|---|
| 1 | apps/x/models.py, migrations/ | makemigrations + migrate |
| 2 | apps/x/serializers.py, views.py | pytest apps/x/tests/ |
| 3 | apps/x/urls.py, integration | pytest + API smoke |
```

### 5. Acceptance Criteria & Rollback
```
## Acceptance Criteria
- [ ] <Measurable: e.g., "POST /api/cart/ returns 201 with entitlement_id in <200ms p99">
- [ ] <Security: e.g., "CV download returns 403 without valid Entitlement">

## Rollback Strategy
- Migration: `python manage.py migrate <app> <previous_migration>`
- Feature flag: <setting name> = False
- Data: <restore point or script>
```

## Checklist (Pre-Submit)
- [ ] `@scout` consulted for existing patterns
- [ ] Two alternatives evaluated with table
- [ ] All 5 sections complete
- [ ] `file:line` citations for existing code references
- [ ] Financial ops use `transaction.atomic()` + `select_for_update()`
- [ ] Privacy: no PII in candidate serializer
- [ ] Configurable: no hardcoded business rules
- [ ] Migration reversible or rollback documented