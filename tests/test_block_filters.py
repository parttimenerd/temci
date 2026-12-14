"""
Tests for the --included_blocks filter matrix (tags vs ids vs descriptions,
plain strings vs regular expressions, across exec/shell/short/report).

Regression tests for the residual bug hunt:
- an id-only filter must not break the auto-report after `temci exec` (ids are
  not resolvable on the RunData side),
- patterns that match nothing (typos, invalid regexes) must fail loudly even
  when other patterns do match (previously silently dropped),
- a string `tags` value in a report yaml must not be iterated character-wise.
"""

import logging

from temci.scripts.cli import ErrorCode
from tests.utils import run_temci, run_temci_proc

IN = [
    {"attributes": {"description": "alpha", "tags": ["foo", "baz"]}, "run_config": {"cmd": "echo alpha"}},
    {"attributes": {"description": "beta (gamma)", "tags": ["foo"]}, "run_config": {"cmd": "echo beta"}},
    {"attributes": {"description": "dtheta", "tags": ["num"]}, "run_config": {"cmd": "echo dtheta"}},
]

RO = [
    {"attributes": {"description": "alpha", "tags": ["foo", "baz"]}, "data": {"p": [1.0, 1.1, 1.2]}},
    {"attributes": {"description": "beta (gamma)", "tags": ["foo"]}, "data": {"p": [2.0, 2.1, 2.2]}},
    {"attributes": {"description": "dtheta", "tags": ["num"]}, "data": {"p": [3.0, 3.1, 3.2]}},
]

EXEC = "exec in.yaml --runs 1 --discarded_runs 0"


def _out_descs(result):
    blocks = result.yaml_contents.get("out.yaml", [])
    return [b["attributes"]["description"] for b in blocks if isinstance(b, dict) and "attributes" in b]


def test_filter_by_tag_end_to_end():
    r = run_temci("{} --included_blocks foo --out out.yaml".format(EXEC), files={"in.yaml": IN})
    assert _out_descs(r) == ["alpha", "beta (gamma)"]
    assert "alpha" in r.out and "beta (gamma)" in r.out and "dtheta" not in r.out


def test_filter_by_id_end_to_end_auto_report():
    """Filtering by block number must also work in the report shown after benchmarking."""
    r = run_temci("{} --included_blocks 1 --out out.yaml".format(EXEC), files={"in.yaml": IN})
    assert _out_descs(r) == ["beta (gamma)"]
    assert "beta (gamma)" in r.out and "alpha" not in r.out


def test_filter_by_description_regex():
    r = run_temci("{} --included_blocks alph.* --out out.yaml".format(EXEC), files={"in.yaml": IN})
    assert _out_descs(r) == ["alpha"]


def test_filter_plain_special_char_description_and_tag_regex():
    # plain descriptions containing regex metacharacters still match exactly
    r = run_temci("{} --included_blocks 'beta (gamma)'".format(EXEC), files={"in.yaml": IN})
    assert "beta (gamma)" in r.out and "alpha" not in r.out
    # a regex may match a tag (baz belongs only to alpha; fullmatch semantics)
    r = run_temci(EXEC + " --included_blocks ba[rz]", files={"in.yaml": IN})
    assert "alpha" in r.out and "beta" not in r.out and "dtheta" not in r.out


def test_filter_id_regex_fullmatch():
    r = run_temci(EXEC + " --included_blocks [0-2] --out out.yaml", files={"in.yaml": IN})
    assert _out_descs(r) == ["alpha", "beta (gamma)", "dtheta"]


def test_filter_unmatched_pattern_mixed_fails_loudly(caplog):
    """A second, typo'd pattern must not be silently dropped when the first one matches."""
    with caplog.at_level(logging.ERROR):
        r = run_temci(EXEC + " --included_blocks alpha --included_blocks nosuch.*",
                      files={"in.yaml": IN}, expect_success=False)
    assert r.ret_code == 255, repr(r)
    combined = r.out + r.err + caplog.text
    assert "match no program block" in combined
    assert "nosuch.*" in combined


def test_filter_invalid_regex_mixed_fails_loudly(caplog):
    with caplog.at_level(logging.ERROR):
        r = run_temci(EXEC + " --included_blocks alpha --included_blocks [",
                      files={"in.yaml": IN}, expect_success=False)
    assert r.ret_code == 255, repr(r)
    assert "match no program block" in (r.out + r.err + caplog.text)


def test_filter_id_out_of_range_fails_loudly(caplog):
    with caplog.at_level(logging.ERROR):
        r = run_temci(EXEC + " --included_blocks 7", files={"in.yaml": IN}, expect_success=False)
    assert r.ret_code == 255, repr(r)
    assert "None of the 3 program blocks matches" in (r.out + r.err + caplog.text)


def test_filter_all_mixed_with_other_pattern_fails_loudly(caplog):
    """"all" only works alone; mixing it with other patterns must not hide a typo."""
    with caplog.at_level(logging.ERROR):
        r = run_temci(EXEC + " --included_blocks all --included_blocks alpha",
                      files={"in.yaml": IN}, expect_success=False)
    assert r.ret_code == 255, repr(r)
    assert "match no program block" in (r.out + r.err + caplog.text)


def test_report_filter_by_tag_and_unmatched(caplog):
    r = run_temci("report ro.yaml --included_blocks num", files={"ro.yaml": RO})
    assert "dtheta" in r.out and "alpha" not in r.out
    with caplog.at_level(logging.ERROR):
        r = run_temci("report ro.yaml --included_blocks alpha --included_blocks zzz",
                      files={"ro.yaml": RO}, expect_success=False)
    assert r.ret_code == 255, repr(r)
    assert "match no benchmark block" in (r.out + r.err + caplog.text)


def test_report_filter_by_positional_id():
    """
    Numeric --included_blocks tokens now resolve on the report side too: a RunData's
    id is its index in the stored program-block order of the report input (the ids of
    the RunProgramBlocks that produced the yaml were 0..n-1 in exactly that order).
    This replaces the old "ids are unsupported for reports" behavior (which existed
    because RunData carried no ids at all; b6cb0a1 fixed only the auto-report path).
    """
    r = run_temci("report ro.yaml --included_blocks 0 --included_blocks 2", files={"ro.yaml": RO})
    assert r.ret_code == 0, repr(r)
    assert "alpha" in r.out and "dtheta" in r.out
    assert "beta (gamma)" not in r.out
    r = run_temci("report ro.yaml --included_blocks 1", files={"ro.yaml": RO})
    assert "beta (gamma)" in r.out and "alpha" not in r.out and "dtheta" not in r.out


def test_report_filter_by_positional_id_survives_internal_refiltering():
    """
    The ids must refer to the original file order even after RunDataStatsHelper
    internally clones/filters the run list again (numeric patterns must not
    "renumber" against the already reduced list).
    """
    r = run_temci("report ro.yaml --included_blocks 0 --included_blocks 2 "
                  "--console_baseline alpha", files={"ro.yaml": RO})
    assert r.ret_code == 0, repr(r)
    assert "alpha" in r.out and "dtheta" in r.out and "beta (gamma)" not in r.out


def test_report_filter_id_out_of_range_fails_loudly(caplog):
    """An id beyond the stored program blocks must still fail loudly."""
    with caplog.at_level(logging.ERROR):
        r = run_temci("report ro.yaml --included_blocks 7", files={"ro.yaml": RO}, expect_success=False)
    assert r.ret_code == 255, repr(r)
    assert "None of the benchmark blocks matches" in (r.out + r.err + caplog.text)


def test_report_filter_by_id_on_executed_run_output():
    """Same via a real exec: report the produced run_output.yaml by block index."""
    r = run_temci(EXEC + " --out out.yaml", files={"in.yaml": IN})
    out_yaml = r.yaml_contents["out.yaml"]
    r = run_temci("report out.yaml --included_blocks 0 --included_blocks 2",
                  files={"out.yaml": out_yaml})
    assert r.ret_code == 0, repr(r)
    assert "alpha" in r.out and "dtheta" in r.out and "beta (gamma)" not in r.out


def test_report_string_tags_not_iterated_charwise(caplog):
    """tags: slow (string, not list) must match as a whole tag, never per character."""
    files = {"ro.yaml": [{"attributes": {"description": "strtag", "tags": "slow"}, "data": {"p": [1, 2]}}]}
    with caplog.at_level(logging.ERROR):
        r = run_temci("report ro.yaml --included_blocks s", files=files, expect_success=False)
    assert r.ret_code == 255, repr(r)
    r = run_temci("report ro.yaml --included_blocks slow", files=files)
    assert "strtag" in r.out


def test_shell_driver_filter_by_tag():
    shell_in = [
        {"attributes": {"description": "sh-one", "tags": ["grp1"]}, "run_config": {"run_cmd": "echo one"}},
        {"attributes": {"description": "sh-two", "tags": ["grp2"]}, "run_config": {"run_cmd": "echo two"}},
    ]
    # the shell driver stores no data and writes through to the terminal (bypassing CliRunner),
    # so run it as a real subprocess and observe which block's command ran
    r = run_temci_proc("shell in.yaml --included_blocks grp1 --runs 1 --discarded_runs 0",
                       files={"in.yaml": shell_in})
    assert "one" in r.out and "two" not in r.out


def test_shell_driver_unmatched_pattern_fails_loudly(caplog):
    shell_in = [
        {"attributes": {"description": "sh-one", "tags": ["grp1"]}, "run_config": {"run_cmd": "echo one"}},
        {"attributes": {"description": "sh-two", "tags": ["grp2"]}, "run_config": {"run_cmd": "echo two"}},
    ]
    with caplog.at_level(logging.ERROR):
        r = run_temci("shell in.yaml --included_blocks grp1 --included_blocks grp9 --runs 1 --discarded_runs 0",
                      files={"in.yaml": shell_in}, expect_success=False)
    assert r.ret_code == 255, repr(r)
    assert "match no program block" in (r.out + r.err + caplog.text)


def test_short_exec_partial_unmatched_fails_loudly(caplog):
    with caplog.at_level(logging.ERROR):
        r = run_temci("short exec ls --included_blocks ls --included_blocks zzz "
                      "--runs 1 --discarded_runs 0", expect_success=False)
    assert r.ret_code == 255, repr(r)
    assert "match no program block" in (r.out + r.err + caplog.text)


def test_short_exec_filter_by_id():
    r = run_temci("short exec echo hi --included_blocks 0 --runs 1 --discarded_runs 0", expect_success=False)
    assert r.ret_code == 0, repr(r)
