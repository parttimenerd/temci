"""
Tests for reporters
"""
import json

from tests.utils import run_temci, run_temci_proc


def test_console_reporter_auto_mode():
    d = lambda d: {
        "attributes": {"description": "XYZ" + d},
        "data": {"p": [1]}
    }
    out = run_temci("report in.yaml --console_mode auto",
                    files={
                        "in.yaml": [d(""), d(""), d(""), d("W"), d("X")]
                    }).out
    assert "Report for XYZ" in out
    assert any("XYZ [1]" in l and "XYZ [2]" in l for l in out.split("\n"))
    assert "XYZX" in out


def test_support_multiple_inputs():
    d = lambda: {
        "attributes": {"description": "XYZ"},
        "data": {"p": [1]}
    }
    out = run_temci("report in1.yaml in2.yaml --console_mode auto",
                    files={
                        "in1.yaml": [d()],
                        "in2.yaml": [d(), d()]
                    }).out
    assert any("XYZ [1]" in l and "XYZ [2]" in l for l in out.split("\n"))


def test_html2_with_single():
    assert "report.html" in run_temci("report --reporter html2 in.yaml", files={
        "in.yaml": [
            {
                "attributes": {"description": "XYZ"},
                "data": {"p": [1]}
            }
        ]
    }).file_contents


def test_properties_regexp():
    out = run_temci(r"report in.yaml --properties 'p.*'", files={
        "in.yaml": [
            {
                "attributes": {"description": "XYZ"},
                "data": {"p456": [1], "z111": [2]}
            }
        ]
    }).out
    assert "p456" in out and "z111" not in out


def test_console_baseline():
    run_temci(r"report in.yaml --console_baseline base", files={
        "in.yaml": [
            {
                "attributes": {"description": "XYZ"},
                "data": {"p456": [1], "z111": [2]}
            },
            {
                "attributes": {"description": "base"},
                "data": {"p456": [1], "z111": [2]}
            }
        ]
    }).out


def test_console_baseline_no_nan():
    """
    Issue #155: properties with zero variance and zero means must not make the
    console baseline report print `nan%`, `-inf%` or `nan` values.
    """
    out = run_temci(r"report in.yaml --console_baseline base", files={
        "in.yaml": [
            {  # equal blocks with a constant and a constant-zero property
                "attributes": {"description": "X"},
                "data": {"a": [1, 1, 1], "b": [0, 0, 0]}
            },
            {
                "attributes": {"description": "base"},
                "data": {"a": [1, 1, 1], "b": [0, 0, 0]}
            },
            {  # zero mean block against a nonzero baseline
                "attributes": {"description": "zero"},
                "data": {"a": [0, 0, 0], "b": [0, 0, 0]}
            },
            {  # nonzero block against a zero baseline (relative mean is truly infinite)
                "attributes": {"description": "one"},
                "data": {"a": [1, 1, 1], "b": [1, 1, 1]}
            },
        ]
    }).out
    assert "nan" not in out.lower()
    from temci.utils.number import NAN_PLACEHOLDER
    assert NAN_PLACEHOLDER in out  # the placeholder is printed instead
    # the geometric mean line must render placeholder or a real percentage, never nan
    for line in out.split("\n"):
        if line.startswith("geometric mean"):
            assert "nan" not in line
            assert "–" in line or "%" in line


def test_console_baseline_zero_variance():
    """Issue #155: the concrete repro of the issue - constant properties vs. baseline."""
    out = run_temci(r"report in.yaml --console_baseline base", files={
        "in.yaml": [
            {
                "attributes": {"description": "block_a"},
                "data": {"p": [2.5, 2.5, 2.5]}
            },
            {
                "attributes": {"description": "base"},
                "data": {"p": [2.5, 2.5, 2.5]}
            }
        ]
    }).out
    assert "nan%" not in out
    assert "nan" not in out.lower()


def test_all_reporters():
    from temci.report.report import ReporterRegistry
    for name, rep in ReporterRegistry.registry.items():
        print(name)
        run_temci_proc("report --reporter {} in.yaml".format(name), files={
            "in.yaml": [
                {
                    "attributes": {"description": "XYZ"},
                    "data": {"p": [1, 2]}
                }
            ]
        })


def test_codespeed_reporter():
    d = lambda: {
        "attributes": {"description": "XYZ"},
        "data": {"p": [1]}
    }
    out = run_temci("report in.yaml",
                    settings={
                        "report": {
                            "reporter": "codespeed",
                            "codespeed_misc": {"project": "test"}
                        }
                    },
                    files={
                        "in.yaml": [d()],
                    }).out
    j = json.loads(out)
    assert len(j) == 1
    assert j[0]["benchmark"] == "XYZ: p"


def test_codespeed_reporter_failed():
    d = lambda: {
        "attributes": {"description": "XYZ"},
        "data": {"p": [1]}
    }
    e = lambda: {
        "attributes": {"description": "ZYX"},
        "data": {},
        "error": {"message": "no", "error_output": "", "output": "", "return_code": 1}
    }
    out = run_temci("report in.yaml",
                    settings={
                        "report": {
                            "reporter": "codespeed",
                            "codespeed_misc": {"project": "test"}
                        }
                    },
                    files={
                        "in.yaml": [d(), e()],
                    }).out
    j = json.loads(out)
    assert len(j) == 1


def _failed_run(data=None):
    return {
        "attributes": {"description": "broken"},
        "data": data or {},
        "error": {
            "message": "compiler failed",
            "error_output": "fatal: compiler exploded",
            "output": "partial stdout",
            "return_code": 1
        }
    }


def test_console_reporter_includes_error_output_issue_138():
    result = run_temci("report in.yaml", files={"in.yaml": [_failed_run()]})
    assert "compiler failed" in result.out
    assert "fatal: compiler exploded" in result.out
    assert "partial stdout" in result.out


def test_velcom_reporter_includes_error_output_without_measurements_issue_138():
    successful_run = {"attributes": {"description": "working"}, "data": {"p": [1, 2]}}
    result = run_temci("report in.yaml --reporter velcom", files={
        "in.yaml": [_failed_run(), successful_run]
    })
    report = json.loads(result.out)
    error = report["broken"]["error"]
    assert error["unit"] == ""
    assert error["interpretation"] == "NEUTRAL"
    assert "compiler failed" in error["error"]
    assert "fatal: compiler exploded" in error["error"]
    assert "partial stdout" in error["error"]


def test_velcom_error_measurements_include_error_output_issue_138():
    result = run_temci("report in.yaml --reporter velcom", files={
        "in.yaml": [_failed_run({"p": [1]})]
    })
    report = json.loads(result.out)
    error = report["broken"]["p"]
    assert error["unit"] == "p"
    assert error["interpretation"] == "LESS_IS_BETTER"
    assert "fatal: compiler exploded" in error["error"]
    assert "partial stdout" in error["error"]


def test_velcom_total_failure_includes_error_output_issue_138():
    result = run_temci("report in.yaml --reporter velcom", files={"in.yaml": [_failed_run()]})
    report = json.loads(result.out)
    assert "fatal: compiler exploded" in report["error"]
    assert "partial stdout" in report["error"]


def test_velcom_error_output_is_bounded_issue_138():
    failed = _failed_run()
    failed["error"]["error_output"] = "beginning" + ("x" * 5000) + "tail"
    result = run_temci("report in.yaml --reporter velcom", files={"in.yaml": [failed]})
    message = json.loads(result.out)["error"]
    assert "characters omitted" in message
    assert "tail\nReturn code: 1" in message
    assert "beginning" not in message
