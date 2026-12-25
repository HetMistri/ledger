# ADR-004: Money

## Status

Accepted — approved by project owner on 2026-12-25

## Context

Financial computations (premiums, commissions, overcharges) must be exact. Floating-point arithmetic is inexact and cannot reliably represent paise, and decimal types still require explicit precision handling across many computations. All monetary values must be handled consistently in the financial computation path.

## Decision

Accepted. All monetary values are integer paise (INR only; `currency = "INR"`). No float arithmetic in the financial computation path, no implicit currency conversion, and integer paise at the ingestion boundary. Conversion between paise and decimal display units happens only at presentation boundaries.

Demo figures: 10,000,000 INR premium = 1,000,000,000 paise; stated 32.5% commission = 3,250,000 INR = 325,000,000 paise; required 30% commission = 300,000,000 paise; overcharge = 250,000 INR = 25,000,000 paise.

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
