# ADR-003: Approval Gate

## Status

Accepted — 2026-12-25

## Context

LLM extraction produces extraction drafts that must not be promoted without human review. Without an approval gate, superseded clauses or wrong addenda could become active rule versions and corrupt premiums and commissions in the deterministic engine. Every rule version must also remain inactive until all contained clause/addendum extraction drafts are approved.

## Decision

Recommended — pending final approval. Every ExtractionDraft must be approved (or rejected) before its content is promoted; a RuleVersion can be active only if all contained clause/addendum extraction drafts are approved; activation is an explicit operation.

## Consequences

- No extraction draft content is promoted without explicit human approval or rejection.
- A RuleVersion becomes eligible for activation only after all contained clause/addendum extraction drafts are approved.
- Activation remains a separate explicit operation, so rule versions never become active implicitly.

## Alternatives

| Approach | Latency | Complexity | Maintainability | Migration Risk | Verdict |
| --- | --- | --- | --- | --- | --- |
| Auto-activate after extraction | Low | Low | Low | Low | ❌ Rejected |
| Per-clause approval | Medium | Medium | Medium | Medium | ❌ Rejected |
| No gate | Low | Low | Low | High | ❌ Rejected |


## Deviation note (2026-12-25 audit)

Implementation is stricter than this ADR: activation checks every extraction draft for the contract, not only drafts contained in the rule version. See docs/OPEN_QUESTIONS.md (Activation precondition scope).
