"""Regression tests for the command line option layer."""
import temci.run.run_driver_plugin  # noqa: F401 - registers exec plugins
from temci.utils.click_helper import CmdOption, dedup_options


def test_value_option_wins_over_shadowing_flag():
    value_opt = CmdOption("discarded_runs", settings_key="run/discarded_runs")
    flag_opt = CmdOption("discarded_runs",
                         settings_key="run/exec_plugins/discarded_runs_active")
    assert flag_opt.is_flag
    assert not value_opt.is_flag

    res = dedup_options([flag_opt, value_opt])
    assert len(res) == 1
    assert res[0] is value_opt


def test_first_option_wins_for_same_kind_duplicates():
    first = CmdOption("max_runs", settings_key="run/max_runs")
    second = CmdOption("max_runs", settings_key="run/max_runs")
    res = dedup_options([first, second])
    assert res == [first]


def test_flags_are_kept_when_not_shadowed():
    flag = CmdOption("nice", settings_key="run/exec_plugins/nice_active")
    other = CmdOption("runs", settings_key="run/runs")
    res = dedup_options([flag, other])
    assert [o.option_name for o in res] == ["nice", "runs"]
