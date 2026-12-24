# ADR-002: Version Resolution & Addendum Precedence

## Status

Proposed — pending final approval

## Context

Reinsurers receive quarterly statements (bordereaux) from insurers (cedants). Over time, treaty addenda override earlier clauses, and commissions fluctuate based on sliding-scale loss ratios. Manual reconciliation misses subtle discrepancies, and off-the-shelf LLMs fail when asked to audit statements because they silently apply superseded clauses or hallucinate sliding-scale commission math across multi-period addenda. A deterministic rule version resolution algorithm is needed so the engine always applies the correct active clause version and addendum precedence.

## Decision

Recommended — pending final approval. Version resolution algorithm, restated as steps:

1. For a contract and date, a clause version is a candidate for a clause code if its effective_from <= date and (its effective_to is null or effective_to >= date).
2. Among the active clause versions for a clause code, the active clause version is the one with the highest version (greatest version number).
3. An addendum is active for a date if its target clause code matches and its effective_from <= date and (its effective_to is null or effective_to >= date).
4. If multiple active addenda target the same clause, choose by greatest effective_from, then greatest version_number, then greatest source_order.
5. Addenda override matching clause fields; additive fields are merged with addendum precedence.

## Consequences

- The active clause version and applicable addenda are derived deterministically from dates, version numbers, and source order.
- Addenda can override clause fields and merge additive fields with addendum precedence, without manual per-clause configuration.
- Rule versions remain inactive until their contained extraction drafts are approved and activation is explicit (see ADR-003).

## Alternatives

| Approach | Latency | Complexity | Maintainability | Migration Risk | Verdict |
| --- | --- | --- | --- | --- | --- |
| Manual mapping | Medium | Low | Low | Low | ❌ Rejected |
| Effective-date only without addenda precedence | High | Medium | Low | Medium | ❌ Rejected |
| Per-clause manual config | Medium | Low | Low | Low | ❌ Rejected |
