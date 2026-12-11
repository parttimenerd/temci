"""Tests for the command line subcommands that were not exercised before."""
import os

import temci.scripts.version
from tests.utils import run_temci


def test_version_command():
    result = run_temci("version")
    assert result.out.strip().split("\n")[-1] == temci.scripts.version.version


def test_baseline_report_uses_the_baseline_block_and_complement_pvalue():
    # QA bug (README writer): _report_block_with_baseline printed the block's own
    # description/count as the baseline and the raw p-value as confidence
    result = run_temci(
        "report r.yaml --console_baseline fast --properties etime",
        files={"r.yaml": [
            {"attributes": {"description": "fast"}, "data": {"etime": [1.0, 1.1, 0.9, 1.0]}},
            {"attributes": {"description": "slow"}, "data": {"etime": [5.0, 5.2, 4.8, 5.0]}},
            {"property_descriptions": {"etime": "elapsed"}}]})
    assert result.ret_code == 0
    assert "with baseline fast" in result.out
    baseline_line = [l for l in result.out.splitlines() if "with baseline" in l][0]
    assert "with baseline slow" not in baseline_line
    assert "(    4) with baseline fast" in baseline_line
    # p ~ 0 -> confidence must be reported as 1-p (100%), like the pair report
    conf_lines = [l for l in result.out.splitlines() if "confidence" in l]
    assert any("confidence =  100%" in l for l in conf_lines), conf_lines


def test_baseline_pattern_with_regex_metacharacters_issue_153_followup():
    # QA bug (README writer, second report): the baseline pattern was passed as a
    # bare str to filter_runs, so blocks not matching it were compared against
    # single characters -> re.error for patterns like "fast (v1)"
    result = run_temci(
        'report r.yaml --console_baseline "fast (v1)" --properties etime',
        files={"r.yaml": [
            {"attributes": {"description": "fast (v1)"}, "data": {"etime": [1.0, 1.1, 0.9, 1.0]}},
            {"attributes": {"description": "slow (v1)"}, "data": {"etime": [5.0, 5.2, 4.8, 5.0]}},
            {"property_descriptions": {"etime": "elapsed"}}]})
    assert result.ret_code == 0, result.out
    assert "with baseline fast (v1)" in result.out
def test_csv_reporter_shows_measurements_by_default():
    # QA finding (#154): the default columns were just the descriptions
    run = run_temci("exec bla.yaml --runs 2 --discarded_runs 0", files={
        "bla.yaml": [{"attributes": {"description": "c"}, "run_config": {"run_cmd": "true"}}]})
    assert run.ret_code == 0
    run_output = run.yaml_contents["run_output.yaml"]
    result = run_temci("report run_output.yaml --reporter csv --csv_out out.csv",
                       files={"run_output.yaml": run_output})
    csv_text = result.file_contents["out.csv"]
    assert "description" in csv_text and "etime" in csv_text, csv_text
    # a single explicit column spec still works
    result = run_temci("report run_output.yaml --reporter csv --csv_out one.csv "
                       "--csv_columns description,etime[mean]",
                       files={"run_output.yaml": run_output})
    assert result.file_contents["one.csv"].startswith("description,etime[mean]"), \
        result.file_contents["one.csv"]


def test_clean_command(tmp_path):
    # 'clean' removes the temporary directory, so point it at an isolated path
    tmp_dir = str(tmp_path / "temci-tmp")
    os.makedirs(os.path.join(tmp_dir, "sub"))
    result = run_temci("clean", settings={"tmp_dir": tmp_dir})
    assert result.ret_code == 0
    if os.getenv("TEMCI_TEST_CMD", "0") == "1":
        # only the subprocess mode actually removes the directory
        assert not os.path.exists(tmp_dir)


def test_clean_missing_tmp_dir_is_not_an_error(tmp_path):
    result = run_temci("clean", settings={"tmp_dir": str(tmp_path / "nonexistent")})
    assert result.ret_code == 0


def test_completion_bash_command():
    result = run_temci("completion bash")
    file_name = result.out.strip().split("\n")[-1]
    assert file_name.endswith(".sh")
    if os.path.isfile(file_name):
        content = open(file_name).read()
        assert "temci" in content and "_temci()" in content


def test_completion_zsh_command():
    result = run_temci("completion zsh")
    file_name = result.out.strip().split("\n")[-1]
    assert file_name.endswith(".sh")
    if os.path.isfile(file_name):
        content = open(file_name).read()
        assert "#compdef temci" in content


def test_init_settings_command():
    result = run_temci("init settings", files=None)
    assert result.ret_code == 0
    created = [name for name in result.file_contents if name.endswith(".yaml") and "run:" in result.file_contents[name]]
    assert created, repr(result.file_contents.keys())


def test_init_example_is_runnable():
    result = run_temci("init example")
    assert result.ret_code == 0
    assert "example.yaml" in result.file_contents
    from temci.scripts.cli import INIT_EXAMPLE_YAML
    result = run_temci("run example.yaml --discarded_runs 0",
                       files={"example.yaml": INIT_EXAMPLE_YAML})
    assert result.ret_code == 0
    runs = [r for r in result.yaml_contents["run_output.yaml"] if "attributes" in r]
    assert len(runs) == 2
    assert all(len(r["data"]["etime"]) >= 2 for r in runs)


def test_friendly_errors_for_missing_files(caplog):
    # fresh-user audit: no tracebacks for missing run/result files
    import logging as _logging
    with caplog.at_level(_logging.ERROR):
        result = run_temci("run missing.yaml", expect_success=False)
        combined1 = result.out + result.err + caplog.text
        result = run_temci("report", expect_success=False)
        combined2 = result.out + result.err + caplog.text
    assert "Input file 'missing.yaml' doesn't exist" in combined1
    assert "Traceback" not in combined1
    assert "No benchmarking result file" in combined2
    assert "Traceback" not in combined2


def test_setup_command():
    # compiles the helper binaries in the temci scripts directory
    result = run_temci("setup")
    assert result.ret_code == 0


def test_version_flag_reports_current_version():
    result = run_temci("--version")
    assert temci.scripts.version.version in result.out


def test_run_alias_benchmarks():
    result = run_temci(
        "run bla.yaml --runs 1 --discarded_runs 0", files={
            "bla.yaml": [{"attributes": {"description": "yes"}, "run_config": {"run_cmd": "true"}}]})
    runs = [r for r in result.yaml_contents["run_output.yaml"] if "attributes" in r]
    assert len(runs) == 1


def test_velcom_reporter_can_write_to_file():
    result = run_temci("exec bla.yaml --runs 2 --discarded_runs 0", files={
        "bla.yaml": [{"attributes": {"description": "v"}, "run_config": {"run_cmd": "true"}}]})
    run_output = result.yaml_contents["run_output.yaml"]
    result = run_temci("report run_output.yaml --reporter velcom --velcom_out velcom.json",
                       files={"run_output.yaml": run_output})
    assert result.ret_code == 0
    assert "velcom.json" in result.file_contents
    import json
    data = json.loads(result.file_contents["velcom.json"])
    assert data["v"]["etime"]["values"]


def test_swapped_run_bounds_are_swapped_for_blocks_too():
    # min_runs(20 default) > max_runs(4): the labels and the effective bounds must agree
    result = run_temci("exec bla.yaml --discarded_runs 0 --max_runs 4 --no-shuffle", files={
        "bla.yaml": [{"attributes": {"description": "s"}, "run_config": {"run_cmd": "true"}}]})
    assert "20 to 4" not in result.out
    runs = [r for r in result.yaml_contents["run_output.yaml"] if "attributes" in r]
    assert 4 <= len(runs[0]["data"]["etime"]) <= 20


def test_block_max_below_global_min_clamps_labels():
    # QA finding: a block with max_runs=5 next to the global min_runs=20 printed
    # "Benchmark 20 to 5 times"; now the block values override and stay consistent
    result = run_temci("exec bla.yaml --discarded_runs 0 --no-shuffle", files={
        "bla.yaml": [{"attributes": {"description": "c"},
                      "run_config": {"run_cmd": "true", "min_runs": 2, "max_runs": 5}}]})
    assert "20 to" not in result.out
    assert "Benchmark 2 to 5 times" in result.out
    runs = [r for r in result.yaml_contents["run_output.yaml"] if "attributes" in r]
    assert 2 <= len(runs[0]["data"]["etime"]) <= 5
def test_short_shell_direct_invocation():
    # 'short shell' benchmarks the shell driver once
    result = run_temci("short shell true")
    assert result.ret_code == 0


def test_report_baseline_no_nan_issue155():
    """
    Issue #155: with a constant (zero deviation) property the baseline console
    report used to print nan% for the relative mean / geometric-mean row.
    """
    result = run_temci("report in.yaml --console_baseline base", files={
        "in.yaml": [
            {"attributes": {"description": "const"},
             "data": {"p": [3.0, 3.0, 3.0], "z": [0.0, 0.0]}},
            {"attributes": {"description": "base"},
             "data": {"p": [3.0, 3.0, 3.0], "z": [1.0, 1.0]}}
        ]
    })
    assert result.ret_code == 0
    assert "nan" not in result.out.lower()
    assert "with baseline base" in result.out
    assert "geometric mean of relative mean" in result.out
    # the constant property p renders as exact percentage in the significant-digit style
    assert "100.000%" in result.out
