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


def test_format_number_huge_and_tiny_values():
    """SI prefixes end at yotta (1e24); beyond that fall back to e-notation instead of crashing."""
    assert format_number(1e24, scientific_notation=True) == "1.000Y"
    assert format_number(1e-21, scientific_notation=True) == "1.000y"
    assert format_number(1e30, scientific_notation=True) == "1.000e30"
    assert format_number(1e308, scientific_notation=True) == "100.000e306"  # 1e308/1e306 with float fuzz
    assert format_number(1e-24, scientific_notation=True) == "1.000e-24"
    assert format_number(1e-30, scientific_notation=True) == "1.000e-30"
    assert format_number(1e-300, scientific_notation=True) == "1.000e-300"
    # with si_prefixes off the plain e notation is used in any case
    assert format_number(1e30, scientific_notation=True, scientific_notation_si_prefixes=False) == "1.000e30"


def test_format_number_properties_edge_cases():
    """Brief edge cases: negative values, deviation larger than the number, int inputs."""
    # deviation bigger than the number: everything is insignificant, but no crash
    out = format_number(1.0, deviation=1000.0)
    assert "(" in out and ")" in out
    # negative percentages
    assert FNumber(-0.25, is_percent=True).format() == "-25.000%"
    assert FNumber(-0.25, abs_deviation=0.01, is_percent=True).format() == "-2(5).(000)%"  # the "5" is within 2σ
    # ints and int-like values
    assert FNumber(1000000).format().endswith("M")
    assert FNumber(0, abs_deviation=0).format() == "0.000"
    # deviation exactly 0 disables parentheses
    assert "(" not in FNumber(1.5, abs_deviation=0).format()
    # tiny positive with deviation stays finite and parseable
    assert "%" in FNumber(1e-9, abs_deviation=1e-9, is_percent=True).format()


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


def test_fnumber_deviation_convention_is_absolute_end_to_end():
    """
    Regression test for the relative/absolute deviation mix-up: FNumber.__init__
    converted an abs_deviation into a relative one, then handed it to
    format_number(..., is_deviation_absolute=True), and format_number_sn scaled
    it by the SI prefix factor again. Consequences were a wrongly suppressed
    parenthesized region for k-prefixed values (the README's
    `temci format 123456 1234` printed "123.4560k") and an inflated deviation
    for m-prefixed values. The deviation is now absolute in the unit of the
    number throughout, so it scales exactly like the number itself.
    """
    # 123456 ± 1234 → 2σ ≈ 2.5 on the k-scaled value → the ones digit is insignificant
    assert fnumber(123456, abs_deviation=1234) == "12(3).(456)k"
    # a relative deviation describes the same number → the same output
    assert fnumber(123456, rel_deviation=1234/123456) == fnumber(123456, abs_deviation=1234)
    # millisecond scale: 67 ± 7.8 → 2σ ≈ 15.6 → even the tens digit is insignificant
    # (the old code divided the already relative dev by 1e-3, inflating it to 116.4)
    assert fnumber(0.067, abs_deviation=0.0078) == "(67).(000)m"
    # scaling number and deviation by the same SI step must not change the digit pattern
    assert fnumber(0.012345, abs_deviation=0.000123) == "12.(345)m"
    assert fnumber(12345000, abs_deviation=123400) == "12.(345)M"
    # percentages scale the absolute deviation together with the number
    assert FNumber(-0.25, rel_deviation=0.04, is_percent=True).format() == \
        FNumber(-0.25, abs_deviation=0.01, is_percent=True).format() == "-2(5).(000)%"
    # a nonzero deviation against the value 0 stays printable (and honestly insignificant)
    assert fnumber(0, abs_deviation=5) == "(0).(000)"
