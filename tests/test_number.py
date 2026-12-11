"""
Tests for the significant-digit number renderer (temci/utils/number.py),
in particular for its non-finite input handling (issue #155).
"""
import math

from temci.utils.number import format_number, fnumber, FNumber, NAN_PLACEHOLDER


def test_nan_and_inf_placeholders():
    assert format_number(float("nan")) == NAN_PLACEHOLDER
    assert format_number(1.0, deviation=float("nan")) == NAN_PLACEHOLDER
    assert format_number(1.0, deviation=float("inf")) == NAN_PLACEHOLDER  # used to crash
    assert format_number(float("inf")) == "inf"
    assert format_number(float("-inf")) == "-inf"
    assert FNumber(float("nan"), is_percent=True).format() == NAN_PLACEHOLDER
    assert FNumber(float("nan"), abs_deviation=1.0).format() == NAN_PLACEHOLDER


def test_fnumber_is_percent():
    assert FNumber(0.5, is_percent=True).format() == "50.000%"
    # infinite numbers keep the honest inf rendering, even with a nan deviation
    assert FNumber(float("inf"), abs_deviation=float("nan"), is_percent=True).format() == "inf%"


def test_fnumber_zero_value_no_deviation_crash():
    # the relative deviation of 0 is defined as 0, so a finite abs_deviation must not become a placeholder
    assert FNumber(0, abs_deviation=0.1).format() != NAN_PLACEHOLDER
    # a nan relative deviation cannot say anything about significance → placeholder
    assert FNumber(1, rel_deviation=float("nan")).format() == NAN_PLACEHOLDER


def test_format_number_basic():
    assert format_number(1.0, 0.5) == "1.(000)"
    assert format_number(1.56, 0.005) == "1.56(0)"
    assert format_number(1560, scientific_notation=True) == "1.560k"
    assert format_number(1560, scientific_notation_si_prefixes=False, scientific_notation=True) == "1.560e3"
    assert fnumber(2.5, is_percent=True) == "250.000%"


def test_format_number_negative_and_zero():
    # zero renders with the default min decimal places, insignificant ones parenthesized
    assert format_number(0) == "0.0(00)"
    assert format_number(-1.234) == "-1.2(34)"  # with 0 deviation only the first decimal is "significant"
    assert format_number(-1.234, parentheses=False) == "-1.234"
    assert format_number(-0.5, deviation=0.25).startswith("-")


def test_fnumber_bool_int_float():
    assert bool(FNumber(0)) is False
    assert bool(FNumber(1)) is True
    assert int(FNumber(1.7)) == 1
    assert float(FNumber(1.7)) == 1.7
