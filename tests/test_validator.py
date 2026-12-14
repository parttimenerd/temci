"""
Tests for the ExecValidator (run_config/validator): output and return code checks
must raise a BenchmarkingProgramError with a useful message, never crash.
"""
import pytest

from temci.run.run_driver import ExecValidator, BenchmarkingProgramError


def validator(**config) -> ExecValidator:
    full = ExecValidator.config_type_scheme.get_default()
    full.update(config)
    return ExecValidator(full)


def error_message(v: ExecValidator, out="hello world", err="", return_code=0) -> str:
    with pytest.raises(BenchmarkingProgramError) as exc:
        v.validate("cmd", out, err, return_code)
    return exc.value.recorded_error.message


def test_defaults_accept_anything_with_return_code_zero():
    validator().validate("cmd", "whatever", "noise", 0)


def test_expected_output_matching_passes():
    validator(expected_output="hello world").validate("cmd", "  hello world\n", "", 0)


def test_expected_output_mismatch_fails():
    assert "isn't the string 'bye'" in error_message(validator(expected_output="bye"))


def test_expected_err_output_mismatch_fails():
    assert "program error output" in error_message(validator(expected_err_output="x"), err="y")


def test_expected_output_contains_missing_fails():
    msg = error_message(validator(expected_output_contains=["hello", "missing"]))
    assert "doesn't contain the string 'missing'" in msg


def test_expected_output_contains_present_passes():
    validator(expected_output_contains="world").validate("cmd", "hello world", "", 0)


def test_unexpected_output_contains_present_fails():
    assert "contains the string 'world'" in error_message(validator(unexpected_output_contains="world"))


def test_all_failures_are_collected():
    msg = error_message(validator(expected_output="bye", unexpected_output_contains="hello"),
                        return_code=3)
    assert "isn't the string" in msg
    assert "contains the string 'hello'" in msg
    assert "Unexpected return code 3" in msg


def test_unexpected_return_code_mentions_expected_codes():
    msg = error_message(validator(expected_return_code=[0, 2]), return_code=1)
    assert "Unexpected return code 1, expected 0 or 2" in msg
