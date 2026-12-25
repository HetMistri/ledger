"""Deterministic statement reconciliation engine (C4).

Compares computed values derived from the active rule graph against stated
cedant statement amounts using integer paise arithmetic (ADR-004) and emits a
traceable ``ReconciliationResult`` with citations.
"""

from __future__ import annotations

import hashlib
from collections.abc import Iterable
from datetime import date, datetime

from app.engine.commission import calculate_commission
from app.engine.models import (
    AddendumRecord,
    AmbiguousResolutionError,
    ClauseNotFoundError,
    ClauseRecord,
    CommissionFormulaNotConfiguredError,
    CurrencyMismatchError,
    DifferenceKind,
    Discrepancy,
    MetricComparison,
    MoneyValidationError,
    ReconciliationResult,
    ReconciliationStatus,
    ResolutionError,
    RoundingMode,
    StatementInput,
)
from app.engine.money import (
    DEFAULT_CURRENCY,
    bps_to_percent_str,
    classify_difference,
    paise_difference,
    paise_to_display_str,
    ratio_to_bps,
    require_int_bps,
    require_int_paise,
    validate_currency,
)
from app.engine.resolution import resolve_clause

DEFAULT_COMMISSION_CLAUSE_CODE = "COMM-SLIDING-01"


def _deterministic_reconciliation_id(statement: StatementInput, clause_code: str) -> str:
    date_part = (
        statement.resolution_date.isoformat()
        if isinstance(statement.resolution_date, date)
        else str(statement.resolution_date)
    )
    payload = (
        f"{statement.contract_code}|{statement.statement_reference}|"
        f"{date_part}|{clause_code}"
    )
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()[:12]
    return f"recon-{digest}"


def _build_metric_comparison(
    *,
    field: str,
    label: str,
    computed_paise: int,
    stated_paise: int,
    computed_bps: int | None = None,
    stated_bps: int | None = None,
) -> MetricComparison:
    diff_paise = paise_difference(stated_paise, computed_paise)
    diff_kind = classify_difference(diff_paise)
    diff_bps = (
        stated_bps - computed_bps
        if stated_bps is not None and computed_bps is not None
        else None
    )
    return MetricComparison(
        field=field,
        label=label,
        computed_paise=computed_paise,
        stated_paise=stated_paise,
        difference_paise=diff_paise,
        difference_kind=diff_kind,
        computed_bps=computed_bps,
        stated_bps=stated_bps,
        difference_bps=diff_bps,
    )


def reconcile_statement(
    statement: StatementInput,
    clauses: Iterable[ClauseRecord],
    addenda: Iterable[AddendumRecord] = (),
    *,
    target_clause_code: str = DEFAULT_COMMISSION_CLAUSE_CODE,
    reconciliation_id: str | None = None,
    expected_currency: str = DEFAULT_CURRENCY,
    rounding: RoundingMode = RoundingMode.HALF_UP,
) -> ReconciliationResult:
    """Reconcile a statement against the resolved active clause and addenda."""
    recon_id = reconciliation_id or _deterministic_reconciliation_id(
        statement, target_clause_code
    )
    warnings: list[str] = []

    if (
        not statement.statement_reference
        or not statement.statement_reference.strip()
        or isinstance(statement.resolution_date, datetime)
        or not isinstance(statement.resolution_date, date)
    ):
        reason = (
            "statement_reference must be a non-empty string."
            if not statement.statement_reference or not statement.statement_reference.strip()
            else f"resolution_date must be a datetime.date instance, got {type(statement.resolution_date).__name__}."
        )
        return ReconciliationResult(
            reconciliation_id=recon_id,
            statement_reference=statement.statement_reference,
            contract_code=statement.contract_code,
            resolution_date=statement.resolution_date,
            currency=statement.currency,
            status=ReconciliationStatus.INCOMPLETE,
            has_discrepancy=False,
            comparisons=(),
            discrepancies=(),
            overcharge_paise=0,
            citations=(),
            warnings=(reason,),
            discrepancy_summary=reason,
        )

    try:
        currency = validate_currency(statement.currency, expected=expected_currency)
    except CurrencyMismatchError as exc:
        return ReconciliationResult(
            reconciliation_id=recon_id,
            statement_reference=statement.statement_reference,
            contract_code=statement.contract_code,
            resolution_date=statement.resolution_date,
            currency=statement.currency,
            status=ReconciliationStatus.NEEDS_REVIEW,
            has_discrepancy=False,
            comparisons=(),
            discrepancies=(),
            overcharge_paise=0,
            citations=(),
            warnings=(str(exc),),
            discrepancy_summary=str(exc),
        )

    try:
        premium_paise = require_int_paise(
            statement.premium_paise, name="premium_paise", allow_negative=False
        )
        loss_paise = require_int_paise(
            statement.loss_paise, name="loss_paise", allow_negative=False
        )
        stated_comm_paise = require_int_paise(
            statement.stated_commission_paise,
            name="stated_commission_paise",
            allow_negative=False,
        )
        stated_premium_paise = (
            require_int_paise(
                statement.stated_premium_paise,
                name="stated_premium_paise",
                allow_negative=False,
            )
            if statement.stated_premium_paise is not None
            else premium_paise
        )
        stated_loss_paise = (
            require_int_paise(
                statement.stated_loss_paise,
                name="stated_loss_paise",
                allow_negative=False,
            )
            if statement.stated_loss_paise is not None
            else loss_paise
        )
        declared_comm_bps = (
            require_int_bps(
                statement.stated_commission_bps,
                name="stated_commission_bps",
                allow_negative=False,
            )
            if statement.stated_commission_bps is not None
            else None
        )
    except MoneyValidationError as exc:
        return ReconciliationResult(
            reconciliation_id=recon_id,
            statement_reference=statement.statement_reference,
            contract_code=statement.contract_code,
            resolution_date=statement.resolution_date,
            currency=currency,
            status=ReconciliationStatus.INCOMPLETE,
            has_discrepancy=False,
            comparisons=(),
            discrepancies=(),
            overcharge_paise=0,
            citations=(),
            warnings=(str(exc),),
            discrepancy_summary=str(exc),
        )

    try:
        resolved = resolve_clause(
            contract_code=statement.contract_code,
            clause_code=target_clause_code,
            resolution_date=statement.resolution_date,
            clauses=clauses,
            addenda=addenda,
        )
    except ClauseNotFoundError as exc:
        return ReconciliationResult(
            reconciliation_id=recon_id,
            statement_reference=statement.statement_reference,
            contract_code=statement.contract_code,
            resolution_date=statement.resolution_date,
            currency=currency,
            status=ReconciliationStatus.INCOMPLETE,
            has_discrepancy=False,
            comparisons=(),
            discrepancies=(),
            overcharge_paise=0,
            citations=(),
            warnings=(str(exc),),
            discrepancy_summary=str(exc),
        )
    except (AmbiguousResolutionError, ResolutionError) as exc:
        return ReconciliationResult(
            reconciliation_id=recon_id,
            statement_reference=statement.statement_reference,
            contract_code=statement.contract_code,
            resolution_date=statement.resolution_date,
            currency=currency,
            status=ReconciliationStatus.UNABLE_TO_DETERMINE,
            has_discrepancy=False,
            comparisons=(),
            discrepancies=(),
            overcharge_paise=0,
            citations=(),
            warnings=(str(exc),),
            discrepancy_summary=str(exc),
        )

    try:
        computed = calculate_commission(
            resolved,
            premium_paise=premium_paise,
            loss_paise=loss_paise,
            rounding=rounding,
        )
    except CommissionFormulaNotConfiguredError as exc:
        return ReconciliationResult(
            reconciliation_id=recon_id,
            statement_reference=statement.statement_reference,
            contract_code=statement.contract_code,
            resolution_date=statement.resolution_date,
            currency=currency,
            status=ReconciliationStatus.UNABLE_TO_DETERMINE,
            has_discrepancy=False,
            comparisons=(),
            discrepancies=(),
            overcharge_paise=0,
            citations=resolved.citations,
            warnings=(str(exc),),
            discrepancy_summary=str(exc),
        )
    except (MoneyValidationError, ResolutionError) as exc:
        return ReconciliationResult(
            reconciliation_id=recon_id,
            statement_reference=statement.statement_reference,
            contract_code=statement.contract_code,
            resolution_date=statement.resolution_date,
            currency=currency,
            status=ReconciliationStatus.UNABLE_TO_DETERMINE,
            has_discrepancy=False,
            comparisons=(),
            discrepancies=(),
            overcharge_paise=0,
            citations=resolved.citations,
            warnings=(str(exc),),
            discrepancy_summary=str(exc),
        )

    derived_stated_comm_bps: int | None = None
    if premium_paise > 0:
        derived_stated_comm_bps = ratio_to_bps(
            stated_comm_paise, premium_paise, rounding=rounding
        )
        if declared_comm_bps is not None and declared_comm_bps != derived_stated_comm_bps:
            warnings.append(
                f"Declared stated_commission_bps ({bps_to_percent_str(declared_comm_bps)}) "
                f"differs from stated_commission_paise / premium_paise "
                f"({bps_to_percent_str(derived_stated_comm_bps)})."
            )

    effective_stated_comm_bps = (
        declared_comm_bps if declared_comm_bps is not None else derived_stated_comm_bps
    )
    loss_ratio_bps = computed.loss_ratio_bps

    premium_cmp = _build_metric_comparison(
        field="premium",
        label="Ceded Premium",
        computed_paise=premium_paise,
        stated_paise=stated_premium_paise,
    )
    loss_cmp = _build_metric_comparison(
        field="loss",
        label="Incurred Loss",
        computed_paise=loss_paise,
        stated_paise=stated_loss_paise,
        computed_bps=loss_ratio_bps,
        stated_bps=(
            ratio_to_bps(stated_loss_paise, premium_paise, rounding=rounding)
            if premium_paise > 0
            else None
        ),
    )
    commission_cmp = _build_metric_comparison(
        field="commission",
        label="Ceding Commission",
        computed_paise=computed.commission_paise,
        stated_paise=stated_comm_paise,
        computed_bps=computed.rate_bps,
        stated_bps=effective_stated_comm_bps,
    )

    comparisons = (premium_cmp, loss_cmp, commission_cmp)
    discrepancies: list[Discrepancy] = []

    primary_citation = resolved.citations[0]
    citation_ref = (
        f"Addendum {primary_citation.addendum_code} (v{primary_citation.version_number})"
        if primary_citation.addendum_code
        else f"Clause {primary_citation.clause_code} (v{primary_citation.version_number})"
    )

    for cmp in comparisons:
        if cmp.difference_kind == DifferenceKind.MATCH:
            continue
        if cmp.field == "commission":
            stated_rate_text = (
                bps_to_percent_str(cmp.stated_bps) if cmp.stated_bps is not None else "N/A"
            )
            computed_rate_text = (
                bps_to_percent_str(cmp.computed_bps) if cmp.computed_bps is not None else "N/A"
            )
            direction = (
                "overcharge"
                if cmp.difference_kind == DifferenceKind.OVERCHARGE
                else "under-accrual"
            )
            summary = (
                f"Stated ceding commission ({stated_rate_text}, "
                f"{paise_to_display_str(cmp.stated_paise, currency=currency)}) differs from "
                f"required commission ({computed_rate_text}, "
                f"{paise_to_display_str(cmp.computed_paise, currency=currency)}) under "
                f"{citation_ref}: {direction} of "
                f"{paise_to_display_str(abs(cmp.difference_paise), currency=currency)} "
                f"({abs(cmp.difference_paise)} paise)."
            )
        else:
            direction = (
                "overcharge"
                if cmp.difference_kind == DifferenceKind.OVERCHARGE
                else "under-accrual"
            )
            summary = (
                f"{cmp.label} variance ({direction}): stated "
                f"{paise_to_display_str(cmp.stated_paise, currency=currency)} vs computed "
                f"{paise_to_display_str(cmp.computed_paise, currency=currency)} "
                f"({paise_to_display_str(cmp.difference_paise, currency=currency, show_sign=True)})."
            )

        discrepancies.append(
            Discrepancy(
                field=cmp.field,
                kind=cmp.difference_kind,
                amount_paise=cmp.difference_paise,
                rate_diff_bps=cmp.difference_bps,
                summary=summary,
                citations=resolved.citations,
            )
        )

    if discrepancies:
        status = ReconciliationStatus.FAILED
        summary_text = " ".join(d.summary for d in discrepancies)
    elif warnings:
        status = ReconciliationStatus.NEEDS_REVIEW
        summary_text = " ".join(warnings)
    else:
        status = ReconciliationStatus.PASSED
        summary_text = None

    return ReconciliationResult(
        reconciliation_id=recon_id,
        statement_reference=statement.statement_reference,
        contract_code=statement.contract_code,
        resolution_date=statement.resolution_date,
        currency=currency,
        status=status,
        has_discrepancy=bool(discrepancies),
        comparisons=comparisons,
        discrepancies=tuple(discrepancies),
        overcharge_paise=commission_cmp.difference_paise,
        citations=resolved.citations,
        warnings=tuple(warnings),
        discrepancy_summary=summary_text,
    )
