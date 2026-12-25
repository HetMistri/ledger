"""Deterministic version resolution and addenda override precedence (C2).

Implements the exact algorithm documented in docs/adr/ADR-002-version-resolution.md
and docs/ARCHITECTURE.md:

1. A clause version is active for ``(contract_code, resolution_date)`` iff:
   - ``is_active_rule_version`` is ``True`` (ADR-003 human approval gate)
   - ``effective_from <= resolution_date``
   - ``effective_to is None or effective_to >= resolution_date``
2. Among active clause versions for a clause code, select the highest
   ``version_number`` (ties raise ``AmbiguousResolutionError``).
3. An addendum is active iff ``target_clause_code == clause_code``,
   ``is_active_rule_version`` is ``True``, and its effective date window
   includes ``resolution_date``.
4. Multiple active addenda are ordered deterministically by:
   ``(effective_from, version_number, source_order)``.
   Exact ties on all three keys raise ``AmbiguousResolutionError``.
5. Addenda override matching clause fields; additive fields are merged with
   addendum precedence.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from copy import deepcopy
from datetime import date, datetime
from typing import Any

from app.engine.models import (
    AddendumRecord,
    AmbiguousResolutionError,
    Citation,
    ClauseNotFoundError,
    ClauseRecord,
    ResolutionError,
    ResolvedClause,
)


def _require_plain_date(value: object, *, name: str) -> date:
    if isinstance(value, datetime) or not isinstance(value, date):
        raise ResolutionError(
            f"{name} must be a datetime.date instance (not {type(value).__name__})."
        )
    return value


def _validate_effective_window(
    entity_label: str,
    effective_from: date,
    effective_to: date | None,
) -> None:
    eff_from = _require_plain_date(effective_from, name=f"{entity_label}.effective_from")
    if effective_to is not None:
        eff_to = _require_plain_date(effective_to, name=f"{entity_label}.effective_to")
        if eff_to < eff_from:
            raise ResolutionError(
                f"Invalid effective period for {entity_label}: "
                f"effective_to ({eff_to.isoformat()}) precedes "
                f"effective_from ({eff_from.isoformat()})."
            )


def _is_effective_on(
    effective_from: date,
    effective_to: date | None,
    resolution_date: date,
) -> bool:
    if effective_from > resolution_date:
        return False
    return effective_to is None or effective_to >= resolution_date


def _addendum_precedence_key(addendum: AddendumRecord) -> tuple[date, int, int]:
    return (addendum.effective_from, addendum.version_number, addendum.source_order)


def _merge_additive_value(existing: Any, incoming: Any) -> Any:
    """Merge additive fields with incoming addendum precedence."""
    if isinstance(existing, Mapping) and isinstance(incoming, Mapping):
        merged = {k: deepcopy(v) for k, v in existing.items()}
        for key, value in incoming.items():
            if key in merged:
                merged[key] = _merge_additive_value(merged[key], value)
            else:
                merged[key] = deepcopy(value)
        return merged
    if isinstance(existing, list) and isinstance(incoming, list):
        return deepcopy(existing) + deepcopy(incoming)
    return deepcopy(incoming)


def _merge_additive_mapping(
    base: Mapping[str, Any],
    incoming: Mapping[str, Any],
) -> dict[str, Any]:
    merged = {k: deepcopy(v) for k, v in base.items()}
    for key, value in incoming.items():
        if key in merged:
            merged[key] = _merge_additive_value(merged[key], value)
        else:
            merged[key] = deepcopy(value)
    return merged


def resolve_clause(
    contract_code: str,
    clause_code: str,
    resolution_date: date,
    clauses: Iterable[ClauseRecord],
    addenda: Iterable[AddendumRecord] = (),
) -> ResolvedClause:
    """Resolve the active clause version and active addenda deterministically."""
    if not contract_code or not contract_code.strip():
        raise ResolutionError("contract_code must be a non-empty string.")
    if not clause_code or not clause_code.strip():
        raise ResolutionError("clause_code must be a non-empty string.")
    _require_plain_date(resolution_date, name="resolution_date")

    target_contract = contract_code.strip()
    target_clause = clause_code.strip()

    clause_candidates: list[ClauseRecord] = []
    for clause in clauses:
        if clause.contract_code != target_contract or clause.clause_code != target_clause:
            continue
        _validate_effective_window(
            f"clause {clause.clause_code} v{clause.version_number} ({clause.id})",
            clause.effective_from,
            clause.effective_to,
        )
        if not clause.is_active_rule_version:
            continue
        if _is_effective_on(clause.effective_from, clause.effective_to, resolution_date):
            clause_candidates.append(clause)

    if not clause_candidates:
        raise ClauseNotFoundError(
            f"No active clause found for contract '{target_contract}', "
            f"clause '{target_clause}', on {resolution_date.isoformat()}."
        )

    highest_version = max(c.version_number for c in clause_candidates)
    top_clauses = [c for c in clause_candidates if c.version_number == highest_version]
    if len(top_clauses) > 1:
        ids = ", ".join(sorted(c.id for c in top_clauses))
        raise AmbiguousResolutionError(
            f"Ambiguous active clause resolution for contract '{target_contract}', "
            f"clause '{target_clause}' on {resolution_date.isoformat()}: "
            f"multiple active versions tied at v{highest_version} ({ids})."
        )
    base_clause = top_clauses[0]

    active_addenda: list[AddendumRecord] = []
    for addendum in addenda:
        if (
            addendum.contract_code != target_contract
            or addendum.target_clause_code != target_clause
        ):
            continue
        _validate_effective_window(
            f"addendum {addendum.addendum_code} v{addendum.version_number} ({addendum.id})",
            addendum.effective_from,
            addendum.effective_to,
        )
        if not addendum.is_active_rule_version:
            continue
        if _is_effective_on(addendum.effective_from, addendum.effective_to, resolution_date):
            active_addenda.append(addendum)

    # Detect unresolvable ties on all three ADR-002 precedence keys.
    seen_keys: dict[tuple[date, int, int], AddendumRecord] = {}
    for addendum in active_addenda:
        precedence = _addendum_precedence_key(addendum)
        if precedence in seen_keys:
            other = seen_keys[precedence]
            raise AmbiguousResolutionError(
                f"Ambiguous addendum precedence for contract '{target_contract}', "
                f"target clause '{target_clause}' on {resolution_date.isoformat()}: "
                f"'{other.addendum_code}' and '{addendum.addendum_code}' tie on "
                f"(effective_from={precedence[0].isoformat()}, "
                f"version_number={precedence[1]}, source_order={precedence[2]})."
            )
        seen_keys[precedence] = addendum

    # Ascending order so higher-precedence addenda override earlier ones.
    ordered_addenda = tuple(sorted(active_addenda, key=_addendum_precedence_key))

    effective_fields: dict[str, Any] = {
        k: deepcopy(v) for k, v in base_clause.fields.items()
    }
    effective_additive: dict[str, Any] = {
        k: deepcopy(v) for k, v in base_clause.additive_fields.items()
    }

    for addendum in ordered_addenda:
        for key, value in addendum.override_fields.items():
            effective_fields[key] = deepcopy(value)  # type: ignore[index,assignment]
        effective_additive = _merge_additive_mapping(
            effective_additive, addendum.additive_fields
        )

    # Citations list winning addendum first, then earlier addenda, then base clause.
    citations: list[Citation] = []
    if ordered_addenda:
        winner = ordered_addenda[-1]
        citations.append(
            Citation(
                clause_code=target_clause,
                addendum_code=winner.addendum_code,
                version_number=winner.version_number,
                effective_from=winner.effective_from,
                effective_to=winner.effective_to,
                rule_version_id=winner.rule_version_id,
                source_order=winner.source_order,
                source_reference=winner.source_reference,
                excerpt=winner.excerpt,
                precedence_reason=(
                    f"Highest-precedence active addendum for {resolution_date.isoformat()} "
                    f"(effective_from={winner.effective_from.isoformat()}, "
                    f"version_number={winner.version_number}, "
                    f"source_order={winner.source_order})."
                ),
            )
        )
        for earlier in reversed(ordered_addenda[:-1]):
            citations.append(
                Citation(
                    clause_code=target_clause,
                    addendum_code=earlier.addendum_code,
                    version_number=earlier.version_number,
                    effective_from=earlier.effective_from,
                    effective_to=earlier.effective_to,
                    rule_version_id=earlier.rule_version_id,
                    source_order=earlier.source_order,
                    source_reference=earlier.source_reference,
                    excerpt=earlier.excerpt,
                    precedence_reason=(
                        f"Active addendum superseded by {winner.addendum_code} "
                        f"(v{winner.version_number}, source_order={winner.source_order})."
                    ),
                )
            )
        base_reason = (
            f"Base clause v{base_clause.version_number} overridden by "
            f"{winner.addendum_code} on {resolution_date.isoformat()}."
        )
    else:
        base_reason = (
            f"Highest active base clause version (v{base_clause.version_number}) "
            f"with no overriding addenda on {resolution_date.isoformat()}."
        )

    citations.append(
        Citation(
            clause_code=base_clause.clause_code,
            addendum_code=None,
            version_number=base_clause.version_number,
            effective_from=base_clause.effective_from,
            effective_to=base_clause.effective_to,
            rule_version_id=base_clause.rule_version_id,
            source_order=base_clause.source_order,
            source_reference=base_clause.source_reference,
            excerpt=base_clause.excerpt,
            precedence_reason=base_reason,
        )
    )

    return ResolvedClause(
        contract_code=target_contract,
        clause_code=target_clause,
        resolution_date=resolution_date,
        base_clause=base_clause,
        applied_addenda=ordered_addenda,
        effective_fields=effective_fields,
        effective_additive_fields=effective_additive,
        citations=tuple(citations),
    )
