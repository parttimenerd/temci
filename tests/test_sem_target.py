"""Regression tests for benchmarking until a target standard error of the mean (issue #9)."""
import pytest

from tests.utils import run_temci_proc
from temci.run.run_driver import RunProgramBlock

# alternates 0, 10, 0, 10, ... using a counter file next to the run config
_ALT_CMD = ("n=$(cat counter.txt 2>/dev/null || echo 0); "
            "if [ $((n % 2)) -eq 0 ]; then v=0; else v=10; fi; "
            "echo $((n + 1)) > counter.txt; "
            "echo \"value: $v\"")


def _sem_runs(result):
    runs = [run for run in result.yaml_contents["run_output.yaml"] if "attributes" in run]
    return runs[0]["data"]["value"]


def test_block_target_sem_inherits_global_issue_9():
    prior_sem = None
    from temci.utils.settings import Settings
    try:
        Settings().set("run/target_standard_error", 2.0)
        block = RunProgramBlock.from_dict(0, {"run_config": {"run_cmd": "true"}})
        assert block.target_sem == 2.0
        assert block.target_property == "etime"

        block = RunProgramBlock.from_dict(0, {"run_config": {
            "run_cmd": "true", "target_standard_error": 0.5, "target_property": "value"}})
        assert block.target_sem == 0.5
        assert block.target_property == "value"

        # a fixed run count takes precedence over the SEM target
        block = RunProgramBlock.from_dict(0, {"run_config": {"run_cmd": "true", "runs": 3}})
        assert block.target_sem is None
    finally:
        Settings().set("run/target_standard_error", -1)


def test_sem_target_stops_alternating_values_issue_9():
    # values 0, 10, 0, 10: SEM is 5.0 after two, 3.33 after three and 2.89 after four runs
    result = run_temci_proc(
        "exec bla.yaml --discarded_runs 0 --min_runs 2 --max_runs 10",
        files={"bla.yaml": [{
            "attributes": {"description": "alt"},
            "run_config": {
                "run_cmd": "sh -c '{}'".format(_ALT_CMD),
                "runner": "output",
                "target_property": "value",
                "target_standard_error": 3,
            },
        }]},
        timeout=120,
    )
    assert _sem_runs(result) == [0.0, 10.0, 0.0, 10.0]


def test_sem_target_respects_max_runs_issue_9():
    # the target can never be reached for a constant 0/10 alternating series with target SEM 0.01
    result = run_temci_proc(
        "exec bla.yaml --discarded_runs 0 --min_runs 2 --max_runs 3",
        files={"bla.yaml": [{
            "attributes": {"description": "alt"},
            "run_config": {
                "run_cmd": "sh -c '{}'".format(_ALT_CMD),
                "runner": "output",
                "target_property": "value",
                "target_standard_error": 0.01,
            },
        }]},
        timeout=120,
    )
    assert len(_sem_runs(result)) == 3


def test_missing_target_property_is_a_clear_error_issue_9():
    result = run_temci_proc(
        "exec bla.yaml --discarded_runs 0 --min_runs 2 --max_runs 4",
        files={"bla.yaml": [{
            "attributes": {"description": "alt"},
            "run_config": {
                "run_cmd": "sh -c '{}'".format(_ALT_CMD),
                "runner": "output",
                "target_property": "nope",
                "target_standard_error": 1,
            },
        }]},
        expect_success=False, timeout=120,
    )
    combined = result.out + result.err
    assert "Target property 'nope' is not measured" in combined
    assert "value" in combined  # lists the measured properties
