"""Regression tests for per-block run settings (issue #70)."""
import pytest

from tests.utils import run_temci_proc
from temci.run.run_driver import RunProgramBlock


def test_global_only_key_is_rejected_issue_70():
    with pytest.raises(TypeError, match="show_report"):
        RunProgramBlock.from_dict(7, {"run_config": {"run_cmd": "true", "show_report": False}})


def test_plugin_and_runner_keys_are_still_accepted_issue_70():
    block = RunProgramBlock.from_dict(0, {"run_config": {
        "run_cmd": "true",
        "sleep": {"seconds": 1},          # plugin key
        "time": {},                       # runner key
        "some_unknown_extension": 42,     # unknown, non-setting key stays tolerated
    }})
    assert block.data["sleep"]["seconds"] == 1


def test_per_block_max_block_time_accepted_issue_70():
    block = RunProgramBlock.from_dict(0, {"run_config": {
        "run_cmd": "sleep 1", "max_block_time": "2s"}})
    assert block.max_block_time == "2s"

    block = RunProgramBlock.from_dict(0, {"run_config": {"run_cmd": "true"}})
    assert block.max_block_time is None


def test_per_block_max_block_time_stops_long_run_issue_70():
    # a 30s sleep must be killed after the block's 2s max_block_time;
    # without per-block support this test would run into the 30s subprocess timeout
    result = run_temci_proc(
        "exec bla.yaml --runs 1",
        files={"bla.yaml": [{
            "attributes": {"description": "sleeper"},
            "run_config": {"run_cmd": "sleep 30", "max_block_time": "2s"},
        }]},
        expect_success=False, timeout=30,
    )
    combined = result.out + result.err
    assert "hit a timeout after 2 seconds" in combined
    assert "cannot access local variable" not in combined
    assert result.ret_code == 1
    # temci itself must survive the block timeout and record it as an error
    runs = [run for run in result.yaml_contents.get("run_output.yaml", []) if "attributes" in run]
    assert all("error" in run or "internal_error" in run for run in runs)
