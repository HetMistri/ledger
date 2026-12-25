"""Immutable domain contracts and error types for the deterministic engine.

Note: Person B's rule graph models (``app/rules/*``) are not yet implemented.
These stdlib dataclasses define pure structural contracts so Person C's engine
remains deterministic, dependency-free, and straightforward to adapt later.
All monetary fields are integer minor units (paise, INR) per ADR-004.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date
from enum import StrEnum
from typing import Any


class EngineError(Exception):
    """Base error for deterministic engine failures."""


class MoneyValidationError(EngineError):
    """Raised when a monetary or basis-point input violates integer invariants."""


class CurrencyMismatchError(MoneyValidationError):
    """Raised when an operation attempts implicit currency conversion."""


class ResolutionError(EngineError):
    """Raised when treaty rule resolution fails validation."""


class ClauseNotFoundError(ResolutionError):
    """Raised when no active clause matches the contract, code, and date."""


class AmbiguousResolutionError(ResolutionError):
    """Raised when multiple candidates tie on all precedence keys."""


class CommissionFormulaNotConfiguredError(EngineError):
    """Raised when sliding-scale formula rules are requested before approval."""


class ReconciliationStatus(StrEnum):
    """Verification result statuses per AGENTS.md section 10."""

    PASSED = "passed"
    FAILED = "failed"
    NEEDS_REVIEW = "needs_review"
    INCOMPLETE = "incomplete"
    UNABLE_TO_DETERMINE = "unable_to_determine"


class DifferenceKind(StrEnum):
    """Classification of (stated - computed) monetary differences."""

    OVERCHARGE = "overcharge"
    UNDER_ACCRUAL = "under_accrual"
    MATCH = "match"


class RoundingMode(StrEnum):
    """Explicit deterministic integer rounding modes."""

    HALF_UP = "half_up"
    HALF_EVEN = "half_even"
    TRUNCATE = "truncate"


@dataclass(frozen=True, slots=True)
class ClauseRecord:
    """Versioned treaty clause input for deterministic resolution."""

    id: str
    contract_code: str
    clause_code: str
    version_number: int
    effective_from: date
    effective_to: date | None
    fields: Mapping[str, Any] = field(default_factory=dict)
    additive_fields: Mapping[str, Any] = field(default_factory=dict)
    rule_version_id: str | None = None
    source_reference: str = ""
    excerpt: str = ""
    source_order: int = 0
    is_active_rule_version: bool = True


@dataclass(frozen=True, slots=True)
class AddendumRecord:
    """Versioned treaty addendum targeting a clause code."""

    id: str
    contract_code: str
    addendum_code: str
    target_clause_code: str
    version_number: int
    effective_from: date
    effective_to: date | None
    source_order: int
    override_fields: Mapping[str, Any] = field(default_factory=dict)
    additive_fields: Mapping[str, Any] = field(default_factory=dict)
    rule_version_id: str | None = None
    source_reference: str = ""
    excerpt: str = ""
    is_active_rule_version: bool = True


@dataclass(frozen=True, slots=True)
class Citation:
    """Source traceability record attached to resolutions and reconciliations."""

    clause_code: str
    version_number: int
    effective_from: date
    effective_to: date | None
    source_reference: str
    excerpt: str
    addendum_code: str | None = None
    rule_version_id: str | None = None
    source_order: int | None = None
    precedence_reason: str | None = None


@dataclass(frozen=True, slots=True)
class ResolvedClause:
    """Deterministic output of clause version and addendum resolution."""

    contract_code: str
    clause_code: str
    resolution_date: date
    base_clause: ClauseRecord
    applied_addenda: tuple[AddendumRecord, ...]
    effective_fields: dict[str, Any]
    effective_additive_fields: dict[str, Any]
    citations: tuple[Citation, ...]


@dataclass(frozen=True, slots=True)
class StatementInput:
    """Normalized quarterly cedant statement input using integer paise."""

    statement_reference: str
    contract_code: str
    resolution_date: date
    premium_paise: int
    loss_paise: int
    stated_commission_paise: int
    currency: str = "INR"
    stated_commission_bps: int | None = None
    stated_premium_paise: int | None = None
    stated_loss_paise: int | None = None


@dataclass(frozen=True, slots=True)
class CommissionResult:
    """Deterministic commission computation output."""

    commission_paise: int
    rate_bps: int
    basis_premium_paise: int
    loss_ratio_bps: int | None
    rounding_mode: RoundingMode
    calculation_method: str
    citations: tuple[Citation, ...]


@dataclass(frozen=True, slots=True)
class MetricComparison:
    """Computed vs stated comparison for a single statement metric."""

    field: str
    label: str
    computed_paise: int
    stated_paise: int
    difference_paise: int
    difference_kind: DifferenceKind
    computed_bps: int | None = None
    stated_bps: int | None = None
    difference_bps: int | None = None


@dataclass(frozen=True, slots=True)
class Discrepancy:
    """Single detected discrepancy between stated and computed amounts."""

    field: str
    kind: DifferenceKind
    amount_paise: int
    summary: str
    citations: tuple[Citation, ...]
    rate_diff_bps: int | None = None


@dataclass(frozen=True, slots=True)
class ReconciliationResult:
    """Traceable deterministic reconciliation outcome."""

    reconciliation_id: str
    statement_reference: str
    contract_code: str
    resolution_date: date
    currency: str
    status: ReconciliationStatus
    has_discrepancy: bool
    comparisons: tuple[MetricComparison, ...]
    discrepancies: tuple[Discrepancy, ...]
    overcharge_paise: int
    citations: tuple[Citation, ...]
    warnings: tuple[str, ...] = ()
    discrepancy_summary: str | None = None
