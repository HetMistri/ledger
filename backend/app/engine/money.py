"""Integer paise and basis-point arithmetic utilities (C1).

BINDING INVARIANT (ADR-004):
- All monetary values are represented internally as integer paise (INR).
- NO floating-point arithmetic is permitted in any computation path.
- Conversion between paise and decimal display strings occurs strictly at
  presentation or parsing boundaries using pure integer/string math.
"""

from __future__ import annotations

import re

from app.engine.models import (
    CurrencyMismatchError,
    DifferenceKind,
    MoneyValidationError,
    RoundingMode,
)

PAISE_PER_RUPEE: int = 100
BPS_DENOMINATOR: int = 10_000
DEFAULT_CURRENCY: str = "INR"

_TWO_DECIMAL_PATTERN = re.compile(r"^-?\d+(?:\.\d{1,2})?$")
_INVALID_COMMA_PATTERN = re.compile(r"(^,)|,$|,,|,\.|(\.-)|(-,)|(\..*,)")


def require_int_paise(
    value: object,
    *,
    name: str = "amount_paise",
    allow_negative: bool = True,
) -> int:
    """Validate that a monetary input is a strict integer (rejects bool/float/str)."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise MoneyValidationError(
            f"{name} must be an integer paise value, got {type(value).__name__}."
        )
    if not allow_negative and value < 0:
        raise MoneyValidationError(f"{name} cannot be negative, got {value}.")
    return value


def require_int_bps(
    value: object,
    *,
    name: str = "rate_bps",
    allow_negative: bool = False,
    max_bps: int | None = None,
) -> int:
    """Validate that a percentage rate is expressed in integer basis points."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise MoneyValidationError(
            f"{name} must be an integer basis points value, got {type(value).__name__}."
        )
    if not allow_negative and value < 0:
        raise MoneyValidationError(f"{name} cannot be negative, got {value}.")
    if max_bps is not None and value > max_bps:
        raise MoneyValidationError(f"{name} exceeds maximum {max_bps} bps, got {value}.")
    return value


def validate_currency(currency: str, *, expected: str = DEFAULT_CURRENCY) -> str:
    """Validate explicit currency match without implicit conversion."""
    if not isinstance(currency, str) or not currency.strip():
        raise MoneyValidationError("Currency code must be a non-empty string.")
    normalized = currency.strip().upper()
    expected_norm = expected.strip().upper()
    if normalized != expected_norm:
        raise CurrencyMismatchError(
            f"Currency mismatch: expected {expected_norm}, received {normalized}. "
            "Implicit currency conversion is prohibited."
        )
    return normalized


def rupees_str_to_paise(value: str) -> int:
    """Parse a decimal rupee string into exact integer paise without floats."""
    if not isinstance(value, str):
        raise MoneyValidationError(
            f"Expected rupee string for parsing, got {type(value).__name__}."
        )
    raw_trimmed = value.strip()
    if _INVALID_COMMA_PATTERN.search(raw_trimmed):
        raise MoneyValidationError(
            f"Invalid rupee amount '{value}': malformed comma placement."
        )
    cleaned = raw_trimmed.replace(",", "")
    if not cleaned or not _TWO_DECIMAL_PATTERN.match(cleaned):
        raise MoneyValidationError(
            f"Invalid rupee amount '{value}': expected digits with at most 2 decimal places."
        )
    is_negative = cleaned.startswith("-")
    unsigned = cleaned[1:] if is_negative else cleaned
    whole_part, _, frac_part = unsigned.partition(".")
    paise_total = int(whole_part) * PAISE_PER_RUPEE + int(frac_part.ljust(2, "0"))
    return -paise_total if is_negative else paise_total


def percent_str_to_bps(value: str) -> int:
    """Parse a percentage string (e.g. '32.5') into integer basis points without floats."""
    if not isinstance(value, str):
        raise MoneyValidationError(
            f"Expected percentage string for parsing, got {type(value).__name__}."
        )
    cleaned = value.strip().removesuffix("%").strip()
    if not cleaned or not _TWO_DECIMAL_PATTERN.match(cleaned):
        raise MoneyValidationError(
            f"Invalid percentage '{value}': expected digits with at most 2 decimal places."
        )
    is_negative = cleaned.startswith("-")
    unsigned = cleaned[1:] if is_negative else cleaned
    whole_part, _, frac_part = unsigned.partition(".")
    bps_total = int(whole_part) * 100 + int(frac_part.ljust(2, "0"))
    return -bps_total if is_negative else bps_total


def add_paise(left: int, right: int) -> int:
    """Add two integer paise values."""
    return require_int_paise(left, name="left") + require_int_paise(right, name="right")


def sub_paise(left: int, right: int) -> int:
    """Subtract right integer paise from left integer paise."""
    return require_int_paise(left, name="left") - require_int_paise(right, name="right")


def mul_paise_int(amount_paise: int, factor: int) -> int:
    """Multiply integer paise by an integer factor."""
    if isinstance(factor, bool) or not isinstance(factor, int):
        raise MoneyValidationError(
            f"factor must be an integer, got {type(factor).__name__}."
        )
    return require_int_paise(amount_paise, name="amount_paise") * factor


def div_round_int(
    numerator: int,
    denominator: int,
    *,
    rounding: RoundingMode = RoundingMode.HALF_UP,
) -> int:
    """Divide two integers deterministically with no floating-point operations."""
    if isinstance(numerator, bool) or not isinstance(numerator, int):
        raise MoneyValidationError(
            f"numerator must be an integer, got {type(numerator).__name__}."
        )
    if isinstance(denominator, bool) or not isinstance(denominator, int):
        raise MoneyValidationError(
            f"denominator must be an integer, got {type(denominator).__name__}."
        )
    if denominator == 0:
        raise MoneyValidationError("Division by zero is not permitted.")

    negative = (numerator < 0) ^ (denominator < 0)
    abs_num = abs(numerator)
    abs_den = abs(denominator)
    quotient, remainder = divmod(abs_num, abs_den)

    if remainder != 0:
        twice_rem = remainder * 2
        if rounding == RoundingMode.HALF_UP:
            if twice_rem >= abs_den:
                quotient += 1
        elif rounding == RoundingMode.HALF_EVEN:
            if twice_rem > abs_den or (twice_rem == abs_den and quotient % 2 == 1):
                quotient += 1
        elif rounding == RoundingMode.TRUNCATE:
            pass
        else:
            raise MoneyValidationError(f"Unsupported rounding mode: {rounding!r}.")

    return -quotient if negative and quotient != 0 else quotient


def apply_bps(
    amount_paise: int,
    rate_bps: int,
    *,
    rounding: RoundingMode = RoundingMode.HALF_UP,
) -> int:
    """Compute exact integer paise for ``amount_paise * rate_bps / 10_000``."""
    valid_amount = require_int_paise(amount_paise, name="amount_paise")
    valid_bps = require_int_bps(rate_bps, name="rate_bps", allow_negative=True)
    return div_round_int(valid_amount * valid_bps, BPS_DENOMINATOR, rounding=rounding)


def ratio_to_bps(
    numerator_paise: int,
    denominator_paise: int,
    *,
    rounding: RoundingMode = RoundingMode.HALF_UP,
) -> int:
    """Convert ``numerator_paise / denominator_paise`` into integer basis points."""
    valid_num = require_int_paise(numerator_paise, name="numerator_paise")
    valid_den = require_int_paise(denominator_paise, name="denominator_paise")
    if valid_den == 0:
        raise MoneyValidationError(
            "Cannot compute basis-point ratio with zero denominator."
        )
    return div_round_int(valid_num * BPS_DENOMINATOR, valid_den, rounding=rounding)


def paise_difference(stated_paise: int, computed_paise: int) -> int:
    """Compute ``stated_paise - computed_paise`` (positive = overcharge)."""
    return sub_paise(stated_paise, computed_paise)


def classify_difference(difference_paise: int) -> DifferenceKind:
    """Classify a monetary variance without relying on formatting."""
    valid = require_int_paise(difference_paise, name="difference_paise")
    if valid > 0:
        return DifferenceKind.OVERCHARGE
    if valid < 0:
        return DifferenceKind.UNDER_ACCRUAL
    return DifferenceKind.MATCH


def paise_to_display_str(
    amount_paise: int,
    *,
    currency: str = DEFAULT_CURRENCY,
    show_sign: bool = False,
) -> str:
    """Presentation-boundary conversion of integer paise to decimal string."""
    valid = require_int_paise(amount_paise, name="amount_paise")
    is_negative = valid < 0
    rupees, paise = divmod(abs(valid), PAISE_PER_RUPEE)
    sign = "-" if is_negative else ("+" if show_sign and valid > 0 else "")
    return f"{sign}{currency} {rupees:,}.{paise:02d}"


def bps_to_percent_str(rate_bps: int, *, show_sign: bool = False) -> str:
    """Presentation-boundary conversion of integer basis points to percent string."""
    valid = require_int_bps(rate_bps, name="rate_bps", allow_negative=True)
    is_negative = valid < 0
    whole, frac = divmod(abs(valid), 100)
    sign = "-" if is_negative else ("+" if show_sign and valid > 0 else "")
    return f"{sign}{whole}.{frac:02d}%"
