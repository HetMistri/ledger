# ADR-004: Money

## Status

Proposed — pending final approval

## Context

Financial computations (premiums, commissions, overcharges) must be exact. Floating-point arithmetic is inexact and cannot reliably represent paise, and decimal types still require explicit precision handling across many computations. All monetary values must be handled consistently in the financial computation path.

## Decision

Recommended — pending final approval. All monetary values are integer paise (INR); no float arithmetic in the financial computation path.

## Consequences

- All engine arithmetic operates on integers, so computed premiums and commissions are exact.
- Conversion between paise and decimal display units happens only at presentation boundaries.
- Tests can assert exact paise values without tolerance.

## Alternatives

| Approach | Latency | Complexity | Maintainability | Migration Risk | Verdict |
| --- | --- | --- | --- | --- | --- |
| Decimal | Low | Medium | Medium | Medium | ❌ Rejected |
| Float | Low | Low | Low | High | ❌ Rejected |
| Integer minor units (paise) with decimal conversion at boundaries | High | Low | High | Low | ✅ Chosen |
