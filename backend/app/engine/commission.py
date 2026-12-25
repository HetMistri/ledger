"""Deterministic commission calculation from resolved clause + addenda (C3).

Important scope boundary per docs/TODOS.md and docs/OPEN_QUESTIONS.md:
- Sliding-scale loss-ratio commission bands/formula details remain TBD
  (Open — pending final approval).
- This module MUST NOT invent or hardcode unapproved sliding-scale thresholds.
- When a resolved clause declares ``commission_formula == "sliding_scale"``
  without an explicit fixed/overridden integer basis-point rate, it raises
  ``CommissionFormulaNotConfiguredError``.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from app.engine.models import (
    CommissionFormulaNotConfiguredError,
    CommissionResult,
    ResolutionError,
    ResolvedClause,
    RoundingMode,
)
from app.engine.money import (
    BPS_DENOMINATOR,
    apply_bps,
    ratio_to_bps,
    require_int_bps,
    require_int_paise,
)

# Explicit field lookup order after addendum override resolution.
_RATE_BPS_KEYS: tuple[str, ...] = (
    "override_commission_bps",
    "commission_bps",
    "base_commission_bps",
)


def _inspect_field_layer(
    fields: Mapping[str, Any],
    *,
    clause_code: str,
) -> tuple[int, str] | None:
    """Inspect a single clause/addendum field mapping for rate or formula keys.

    Evaluating each precedence layer individually ensures a higher-precedence
    addendum's ``commission_bps`` (or switch to ``sliding_scale``) is never
    shadowed by an earlier addendum's ``override_commission_bps``.
    """
    formula = fields.get("commission_formula")
    has_bands = "sliding_scale_bands" in fields
    has_rate_key = any(key in fields and fields[key] is not None for key in _RATE_BPS_KEYS)

    if (formula == "sliding_scale" or has_bands) and not has_rate_key:
        raise CommissionFormulaNotConfiguredError(
            f"Sliding-scale loss-ratio commission formula for clause "
            f"'{clause_code}' is TBD per docs/OPEN_QUESTIONS.md. "
            "Provide an explicit approved integer rate override or approved formula spec."
        )

    for key in _RATE_BPS_KEYS:
        if key in fields and fields[key] is not None:
            rate_bps = require_int_bps(
                fields[key],
                name=f"effective_fields.{key}",
                allow_negative=False,
                max_bps=BPS_DENOMINATOR,
            )
            return rate_bps, f"fixed_bps:{key}"

    return None


def _extract_rate_bps(resolved: ResolvedClause) -> tuple[int, str]:
    """Extract an explicit integer commission rate (bps) honoring addendum precedence."""
    # Walk active addenda from highest precedence to lowest so newer addenda
    # always supersede older addenda regardless of which rate key name is used.
    for addendum in reversed(resolved.applied_addenda):
        match = _inspect_field_layer(addendum.override_fields, clause_code=resolved.clause_code)
        if match is not None:
            return match

    base_match = _inspect_field_layer(
        resolved.base_clause.fields, clause_code=resolved.clause_code
    )
    if base_match is not None:
        return base_match

    # Fallback for directly constructed ResolvedClause objects in tests/adapters.
    merged_match = _inspect_field_layer(
        resolved.effective_fields, clause_code=resolved.clause_code
    )
    if merged_match is not None:
        return merged_match

    raise ResolutionError(
        f"Resolved clause '{resolved.clause_code}' is missing an explicit integer "
        f"commission rate ({', '.join(_RATE_BPS_KEYS)}). Refusing to assume a default."
    )


def calculate_commission(
    resolved: ResolvedClause,
    *,
    premium_paise: int,
    loss_paise: int | None = None,
    rounding: RoundingMode = RoundingMode.HALF_UP,
) -> CommissionResult:
    """Compute exact integer-paise ceding commission from a resolved clause."""
    valid_premium = require_int_paise(
        premium_paise, name="premium_paise", allow_negative=False
    )

    loss_ratio_bps: int | None = None
    if loss_paise is not None:
        valid_loss = require_int_paise(loss_paise, name="loss_paise", allow_negative=False)
        if valid_premium > 0:
            loss_ratio_bps = ratio_to_bps(valid_loss, valid_premium, rounding=rounding)

    rate_bps, method = _extract_rate_bps(resolved)
    commission_paise = apply_bps(valid_premium, rate_bps, rounding=rounding)

    return CommissionResult(
        commission_paise=commission_paise,
        rate_bps=rate_bps,
        basis_premium_paise=valid_premium,
        loss_ratio_bps=loss_ratio_bps,
        rounding_mode=rounding,
        calculation_method=method,
        citations=resolved.citations,
    )
