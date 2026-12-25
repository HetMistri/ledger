"""Tests for integer paise and basis-point utilities (C1)."""

from __future__ import annotations

import unittest

from app.engine.models import (
    CurrencyMismatchError,
    DifferenceKind,
    MoneyValidationError,
    RoundingMode,
)
from app.engine.money import (
    add_paise,
    apply_bps,
    bps_to_percent_str,
    classify_difference,
    div_round_int,
    mul_paise_int,
    paise_difference,
    paise_to_display_str,
    percent_str_to_bps,
    ratio_to_bps,
    require_int_bps,
    require_int_paise,
    rupees_str_to_paise,
    sub_paise,
    validate_currency,
)


class TestMoneyUtilities(unittest.TestCase):
    def test_require_int_paise_accepts_int_and_rejects_float_bool_str(self) -> None:
        self.assertEqual(require_int_paise(100), 100)
        self.assertEqual(require_int_paise(0), 0)
        self.assertEqual(require_int_paise(-50), -50)

        for bad in (10.0, 10.5, True, False, "100", None):
            with self.assertRaises(MoneyValidationError):
                require_int_paise(bad)

        with self.assertRaises(MoneyValidationError):
            require_int_paise(-1, allow_negative=False)

    def test_require_int_bps_bounds_and_types(self) -> None:
        self.assertEqual(require_int_bps(3000, max_bps=10_000), 3000)
        for bad in (30.0, True, "3000"):
            with self.assertRaises(MoneyValidationError):
                require_int_bps(bad)
        with self.assertRaises(MoneyValidationError):
            require_int_bps(-10)
        with self.assertRaises(MoneyValidationError):
            require_int_bps(10_001, max_bps=10_000)

    def test_validate_currency(self) -> None:
        self.assertEqual(validate_currency("inr"), "INR")
        with self.assertRaises(CurrencyMismatchError):
            validate_currency("USD")
        with self.assertRaises(MoneyValidationError):
            validate_currency("   ")

    def test_string_parsing_without_floats(self) -> None:
        self.assertEqual(rupees_str_to_paise("10,000,000"), 1_000_000_000)
        self.assertEqual(rupees_str_to_paise("3250000.5"), 325_000_050)
        self.assertEqual(rupees_str_to_paise("-250000.75"), -25_000_075)
        with self.assertRaises(MoneyValidationError):
            rupees_str_to_paise("100.123")
        with self.assertRaises(MoneyValidationError):
            rupees_str_to_paise("abc")
        for bad_comma in (",100", "100,", "1,,000", "100.,50"):
            with self.assertRaises(MoneyValidationError):
                rupees_str_to_paise(bad_comma)

        self.assertEqual(percent_str_to_bps("32.5"), 3250)
        self.assertEqual(percent_str_to_bps("30%"), 3000)
        self.assertEqual(percent_str_to_bps("-2.50"), -250)
        with self.assertRaises(MoneyValidationError):
            percent_str_to_bps("12.345")

    def test_integer_arithmetic_and_rounding_modes(self) -> None:
        self.assertEqual(add_paise(100, 250), 350)
        self.assertEqual(sub_paise(350, 100), 250)
        self.assertEqual(mul_paise_int(250, 4), 1000)
        with self.assertRaises(MoneyValidationError):
            mul_paise_int(250, 1.5)  # type: ignore[arg-type]

        # Exact half-way cases: 5 / 2 = 2.5, 3 / 2 = 1.5
        self.assertEqual(div_round_int(5, 2, rounding=RoundingMode.HALF_UP), 3)
        self.assertEqual(div_round_int(3, 2, rounding=RoundingMode.HALF_UP), 2)
        self.assertEqual(div_round_int(5, 2, rounding=RoundingMode.HALF_EVEN), 2)
        self.assertEqual(div_round_int(3, 2, rounding=RoundingMode.HALF_EVEN), 2)
        self.assertEqual(div_round_int(5, 2, rounding=RoundingMode.TRUNCATE), 2)
        self.assertEqual(div_round_int(-5, 2, rounding=RoundingMode.HALF_UP), -3)
        self.assertEqual(div_round_int(-5, 2, rounding=RoundingMode.TRUNCATE), -2)

        with self.assertRaises(MoneyValidationError):
            div_round_int(10, 0)

    def test_apply_bps_and_ratio_to_bps(self) -> None:
        premium = 1_000_000_000  # 10,000,000.00 INR
        self.assertEqual(apply_bps(premium, 3250), 325_000_000)
        self.assertEqual(apply_bps(premium, 3000), 300_000_000)
        self.assertEqual(ratio_to_bps(325_000_000, premium), 3250)
        self.assertEqual(ratio_to_bps(620_000_000, premium), 6200)
        with self.assertRaises(MoneyValidationError):
            ratio_to_bps(100, 0)

    def test_difference_classification_and_display(self) -> None:
        diff = paise_difference(325_000_000, 300_000_000)
        self.assertEqual(diff, 25_000_000)
        self.assertEqual(classify_difference(diff), DifferenceKind.OVERCHARGE)
        self.assertEqual(classify_difference(-1), DifferenceKind.UNDER_ACCRUAL)
        self.assertEqual(classify_difference(0), DifferenceKind.MATCH)

        self.assertEqual(paise_to_display_str(25_000_000, show_sign=True), "+INR 250,000.00")
        self.assertEqual(paise_to_display_str(-50050), "-INR 500.50")
        self.assertEqual(bps_to_percent_str(3250), "32.50%")
        self.assertEqual(bps_to_percent_str(250, show_sign=True), "+2.50%")


if __name__ == "__main__":
    unittest.main()
