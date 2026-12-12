"""
Tests for reporters
"""
import json
import re

from temci.utils.number import NAN_PLACEHOLDER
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


def test_console_baseline_no_match(caplog):
    """A baseline pattern that matches no block must fail loudly, not silently omit the baseline section."""
    import logging as _logging
    with caplog.at_level(_logging.ERROR):
        res = run_temci(r"report in.yaml --console_baseline nosuch", files={
            "in.yaml": [
                {
                    "attributes": {"description": "XYZ"},
                    "data": {"p": [1]}
                },
                {
                    "attributes": {"description": "base"},
                    "data": {"p": [1]}
                }
            ]
        }, expect_success=False)
    combined = res.out + res.err + caplog.text
    assert res.ret_code == 255, repr(res)
    assert "No benchmark block matches the baseline pattern" in combined
    assert "XYZ, base" in combined  # tells the user what could be matched


def test_console_baseline_invalid_regex(caplog):
    """An invalid regex baseline must not produce a re.error traceback (issue hunt, run_driver filter_runs)."""
    import logging as _logging
    with caplog.at_level(_logging.ERROR):
        res = run_temci(r"report in.yaml --console_baseline '[unclosed'", files={
            "in.yaml": [
                {
                    "attributes": {"description": "XYZ"},
                    "data": {"p": [1]}
                },
                {
                    "attributes": {"description": "base"},
                    "data": {"p": [1]}
                }
            ]
        }, expect_success=False)
    combined = res.out + res.err + caplog.text
    assert "Traceback" not in combined
    assert res.ret_code == 255


def test_baseline_pattern_exact_match_with_regex_special_chars():
    """Descriptions that are no valid regex must still match the baseline exactly."""
    out = run_temci(r"report in.yaml --console_baseline 'weird (name'", files={
        "in.yaml": [
            {
                "attributes": {"description": "other"},
                "data": {"p": [1]}
            },
            {
                "attributes": {"description": "weird (name"},
                "data": {"p": [2]}
            }
        ]
    }).out
    assert "with baseline weird (name" in out


def test_included_blocks_no_match_errors(caplog):
    """--included_blocks selecting nothing (exec and report) must error loudly, not 'succeed' empty."""
    import logging as _logging
    files = {"inc.yaml": [
        {"attributes": {"description": "a1"}, "run_config": {"run_cmd": "true"}},
        {"attributes": {"description": "a2"}, "run_config": {"run_cmd": "true"}}
    ]}
    with caplog.at_level(_logging.ERROR):
        r = run_temci("exec inc.yaml --included_blocks zzz --runs 1 --discarded_runs 0",
                      files=files, expect_success=False)
    combined = r.out + r.err + caplog.text
    assert r.ret_code == 255, repr(r)
    assert "None of the 2 program blocks matches the included_blocks filter" in combined
    assert "Available blocks: a1, a2" in combined
    assert "Traceback" not in combined

    r2 = run_temci("report in.yaml --included_blocks nosuch", files={
        "in.yaml": [{"attributes": {"description": "XYZ"}, "data": {"p": [1, 2]}}]
    }, expect_success=False)
    combined2 = r2.out + r2.err + caplog.text
    assert r2.ret_code == 255, repr(r2)
    assert "None of the benchmark blocks matches" in combined2


def test_console_baseline_positions():
    """Every --console_baseline_position must work; 'instead' crashed with UnboundLocalError (bug hunt)."""
    files = {"in.yaml": [
        {"attributes": {"description": "XYZ"}, "data": {"p": [1, 2, 3]}},
        {"attributes": {"description": "base"}, "data": {"p": [2, 3, 4]}}
    ]}
    for pos, expect_normal, expect_baseline in [("each", True, True), ("after", True, True),
                                                ("both", True, True), ("instead", False, True)]:
        out = run_temci("report in.yaml --console_baseline base --console_baseline_position {}".format(pos),
                        files=files).out
        assert "with baseline" in out, pos
        assert ("single benchmarks" in out) == expect_normal, pos
        if pos == "instead":
            assert "XYZ" in out and "Report for" in out
        if pos == "after":
            # the comparison covers every non-baseline block, after the cluster
            assert out.count("with baseline") == 1, pos
        if pos == "both":
            # "both": after each block and after the cluster → twice
            assert out.count("with baseline") == 2, pos


def test_anderson_tester_sanity():
    """
    --tester anderson must produce sane verdicts: it previously forced every
    comparison to 'equal' (max(p, 1) on scipy's [0,1] scale) and crashed with a
    ValueError traceback on degenerate (constant) samples.
    """
    files = {"in.yaml": [
        {"attributes": {"description": "XYZ"}, "data": {"p": [1, 2, 3], "q": [1, 2, 3]}},
        {"attributes": {"description": "base"}, "data": {"p": [2, 3, 4], "q": [4, 5, 6]}}
    ]}
    out = run_temci("report in.yaml --tester anderson", files=files).out
    assert "Unequal program blocks" in out
    # identical constant blocks: uncertain placeholder, no crash
    files2 = {"in.yaml": [
        {"attributes": {"description": "X"}, "data": {"a": [1, 1, 1]}},
        {"attributes": {"description": "base"}, "data": {"a": [1, 1, 1]}}
    ]}
    out2 = run_temci("report in.yaml --tester anderson", files=files2).out
    assert "Traceback" not in out2
    assert "Uncertain program blocks" in out2


def test_properties_filter_no_match_and_invalid_regex(caplog):
    """
    A --properties filter that matches nothing (or is not a valid regex) must fail
    loudly with the available properties instead of emitting an empty report or a
    re.error traceback.
    """
    import logging as _logging
    files = {"in.yaml": [
        {"attributes": {"description": "v1"}, "data": {"latency_ms": [12.9, 12.8]}},
        {"attributes": {"description": "v2"}, "data": {"latency_ms": [36.6, 37.0]}}
    ]}
    with caplog.at_level(_logging.ERROR):
        r = run_temci("report in.yaml --reporter csv --properties 'etime|utime'", files=files,
                      expect_success=False)
        r2 = run_temci("report in.yaml --properties '(latency_ms'", files=files, expect_success=False)
    combined = r.out + r.err + r2.out + r2.err + caplog.text
    assert "Traceback" not in combined
    assert "None of the passed properties" in combined
    assert "latency_ms" in combined
    assert r.ret_code == 255


def test_csv_reporter_robustness(caplog):
    """Empty column specs, empty entries and unknown attributes/properties must error cleanly, not crash."""
    import logging as _logging
    files = {"in.yaml": [
        {
            "attributes": {"description": "block, with comma and \"quotes\""},
            "data": {"etime": [1.0, 2.0], "prop with space": [3, 4]}
        },
        {
            "attributes": {"description": "ünïcödé ✓ block"},
            "data": {"etime": [5.0, 6.0], "prop with space": [7, 8]}
        }
    ]}
    with caplog.at_level(_logging.ERROR):
        # empty spec list
        r = run_temci(r"report in.yaml --reporter csv --csv_columns ''", files=files, expect_success=False)
        assert r.ret_code == 255, repr(r)
        # unknown attribute and unknown property
        r2 = run_temci(r"report in.yaml --reporter csv --csv_columns 'nosuchattr'", files=files,
                       expect_success=False)
        assert r2.ret_code == 255, repr(r2)
        r3 = run_temci(r"report in.yaml --reporter csv --csv_columns 'nosuch[mean]'", files=files,
                       expect_success=False)
        assert r3.ret_code == 255, repr(r3)
    combined = "".join(x.out + x.err for x in (r, r2, r3)) + caplog.text
    assert "Traceback" not in combined
    assert "no valid column specs" in combined
    assert "No attribute 'nosuchattr'" in combined
    assert "No such property 'nosuch'" in combined
    # empty entries inside a list are tolerated
    out = run_temci(r"report in.yaml --reporter csv --csv_columns 'description,,etime[mean]'",
                    files=files).out
    assert out.splitlines()[0] == "description,etime[mean]"
    # quoting of commas and quotes in descriptions, and unicode
    assert '"block, with comma and ""quotes""",1.500' in out
    out = run_temci(r"report in.yaml --reporter csv --csv_columns 'description'", files=files).out
    assert "ünïcödé ✓ block" in out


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


# --- deterministic baseline position semantics (residual deep test) ---

_RO_POSITIONS = [
    {"attributes": {"description": "blk-a"}, "data": {"p": [1.0, 1.1, 1.2]}},
    {"attributes": {"description": "base"}, "data": {"p": [2.0, 2.1, 2.2]}},
    {"attributes": {"description": "blk-b"}, "data": {"p": [3.0, 3.1, 3.2]}},
]

_RO_CLUSTERS = [
    {"attributes": {"description": "X"}, "data": {"p": [1.0, 1.1, 1.2]}},
    {"attributes": {"description": "X"}, "data": {"p": [1.3, 1.4, 1.5]}},
    {"attributes": {"description": "base"}, "data": {"p": [2.0, 2.1, 2.2]}},
    {"attributes": {"description": "Y"}, "data": {"p": [3.0, 3.1, 3.2]}},
]


def _baseline_rows(out):
    """reduce a console report to its ordered skeleton: sections, block rows, comparison rows"""
    def name(line):
        m = re.match(r"^(\S+(?: \[\d+\])?)", line)
        return m.group(1)

    rows = []
    for line in out.splitlines():
        if " with baseline " in line:
            left, _, right = line.partition(" with baseline ")
            rows.append("cmp {}->{}".format(name(left), name(right)))
        elif "single benchmarks)" in line:
            rows.append("block " + name(line))
        elif line.startswith("Report for"):
            rows.append("section " + line[len("Report for "):].strip())
    return rows


def test_baseline_position_each_row_order():
    r = run_temci("report in.yaml --console_baseline base --console_baseline_position each --console_mode single",
                  files={"in.yaml": _RO_POSITIONS})
    assert _baseline_rows(r.out) == [
        "section all runs",
        "block blk-a", "cmp blk-a->base",
        "block base",
        "block blk-b", "cmp blk-b->base",
    ]


def test_baseline_position_after_row_order():
    r = run_temci("report in.yaml --console_baseline base --console_baseline_position after --console_mode single",
                  files={"in.yaml": _RO_POSITIONS})
    assert _baseline_rows(r.out) == [
        "section all runs",
        "block blk-a", "block base", "block blk-b",
        "cmp blk-a->base", "cmp blk-b->base",
    ]


def test_baseline_position_both_row_order():
    """"both" is documented as "after each and after cluster": the duplication is intentional
    (it was the last open question of the overnight report; now pinned)."""
    r = run_temci("report in.yaml --console_baseline base --console_baseline_position both --console_mode single",
                  files={"in.yaml": _RO_POSITIONS})
    assert _baseline_rows(r.out) == [
        "section all runs",
        "block blk-a", "cmp blk-a->base",
        "block base",
        "block blk-b", "cmp blk-b->base",
        "cmp blk-a->base", "cmp blk-b->base",
    ]


def test_baseline_position_instead_row_order():
    r = run_temci("report in.yaml --console_baseline base --console_baseline_position instead --console_mode single",
                  files={"in.yaml": _RO_POSITIONS})
    assert _baseline_rows(r.out) == [
        "section all runs",
        "cmp blk-a->base", "cmp blk-b->base",
    ]


def test_baseline_position_cluster_per_cluster_sections():
    """in cluster mode every position applies per cluster section."""
    base = "report in.yaml --console_baseline base --console_mode cluster"
    each = run_temci(base + " --console_baseline_position each", files={"in.yaml": _RO_CLUSTERS})
    assert _baseline_rows(each.out) == [
        "section X", "block X [0]", "cmp X [0]->base", "block X [1]", "cmp X [1]->base",
        "section base", "block base",
        "section Y", "block Y", "cmp Y->base",
    ]
    after = run_temci(base + " --console_baseline_position after", files={"in.yaml": _RO_CLUSTERS})
    assert _baseline_rows(after.out) == [
        "section X", "block X [0]", "block X [1]", "cmp X [0]->base", "cmp X [1]->base",
        "section base", "block base",
        "section Y", "block Y", "cmp Y->base",
    ]
    instead = run_temci(base + " --console_baseline_position instead", files={"in.yaml": _RO_CLUSTERS})
    assert _baseline_rows(instead.out) == [
        "section X", "cmp X [0]->base", "cmp X [1]->base",
        "section base",
        "section Y", "cmp Y->base",
    ]


def _html2_output(args="report --reporter html2 in.yaml", ro=None):
    r = run_temci(args, files={"in.yaml": ro}, expect_success=False)
    assert r.ret_code == 0, repr(r)
    html = "".join(content for name, content in r.file_contents.items() if name.endswith("report.html"))
    assert html, "html2 produced no report.html"
    return html


def test_html2_survives_inf_values():
    """Blocks with ±inf values used to abort html2 generation with
    'cannot convert float NaN to integer' in the histogram bin computation."""
    ro = [
        {"attributes": {"description": "zero-base"}, "data": {"p": [0.0, 0.0, 0.0]}},
        {"attributes": {"description": "const-five"}, "data": {"p": [5.0, 5.0, 5.0]}},
        {"attributes": {"description": "has-inf"}, "data": {"p": [1.0, float("inf"), 3.0]}},
    ]
    html = _html2_output(ro=ro)
    # no bare nan anywhere (popovers included); the placeholder from the console path is used instead
    assert re.search(r"(?<![A-Za-z_])nan(?![A-Za-z_])", html) is None
    assert NAN_PLACEHOLDER in html
    # ±inf ratios stay rendered as inf%, consistent with the console reporter


def test_html2_zero_baseline_placeholder():
    """A zero baseline against a constant property yields nan/inf ratios; the metric
    tables and popovers must show the placeholder, not 'nan'/'nan%'."""
    ro = [
        {"attributes": {"description": "zero"}, "data": {"p": [0.0, 0.0, 0.0]}},
        {"attributes": {"description": "const"}, "data": {"p": [5.0, 5.0, 5.0]}},
    ]
    html = _html2_output(ro=ro)
    assert "nan%" not in html
    assert re.search(r"(?<![A-Za-z_])nan(?![A-Za-z_])", html) is None
    assert NAN_PLACEHOLDER in html
