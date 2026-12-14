import pytest
import sys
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


def test_no_duplicate_params_on_any_command():
    """Issue #153: stacked option decorators must not emit the same option twice."""
    import click
    import temci.scripts.cli as cli_module

    def walk(cmd, path):
        names = [p.name for p in cmd.params]
        dup = sorted({n for n in names if names.count(n) > 1})
        assert not dup, "duplicate parameters on {}: {}".format(path, dup)
        decls = [tuple(p.opts) for p in cmd.params if isinstance(p, click.Option)]
        assert len(decls) == len(set(decls)), "duplicate option declarations on {}".format(path)
        for name, sub in getattr(cmd, "commands", {}).items():
            walk(sub, path + " " + name)

    walk(cli_module.cli, "cli")


def test_format_accepts_negative_numbers():
    """`temci format -5 2` must render a negative value instead of claiming an unknown option."""
    from tests.utils import run_temci
    res = run_temci("format -5 2")
    # -(5).(000): the absolute deviation convention fix additionally made the
    # ones digit insignificance honest here (5 ± 2σ·2 = 5 ± 4 crosses the digit)
    assert res.out.strip().startswith("-(")


def test_double_dash_passes_separate_arguments(monkeypatch, capsys):
    """
    Regression test for the `--` passthrough: cli_with_verb_arg_handling joined
    everything after `--` into ONE string, so `temci format -- -5000 400` handed
    click the single (non-numeric) argument "-5000 400" and failed with exit 255.
    The remaining argv entries must be passed through separately, making the
    `--` form equivalent to the plain one.
    """
    from temci.scripts import cli as cli_module
    def run(argv):
        monkeypatch.setattr(sys, "argv", argv)
        try:
            cli_module.cli_with_verb_arg_handling()
        except SystemExit as ex:  # click's standalone_mode exits with 0 on success
            assert not ex.code
        return capsys.readouterr().out.strip()
    with_dash = run(["temci", "format", "--", "-5000", "400"])
    plain = run(["temci", "format", "-5000", "400"])
    assert with_dash == plain == "-5.(000)k"


def test_double_dash_keeps_argv_split(monkeypatch):
    """The argv rewrite must not glue the trailing arguments together."""
    from temci.scripts import cli as cli_module
    seen = []
    monkeypatch.setattr(cli_module, "cli", lambda: seen.append(list(sys.argv)))
    monkeypatch.setattr(sys, "argv", ["temci", "format", "--", "-5000", "400"])
    cli_module.cli_with_verb_arg_handling()
    assert seen == [["temci", "format", "-5000", "400"]]


def test_double_dash_preserves_quoted_entries(monkeypatch):
    """
    Quoting edge, truthfully: each already-quoted argv entry after `--` stays a
    separate entry — `temci short exec -- "echo a b" "echo c"` benchmarks TWO
    commands (verified live: report shows blocks "echo a b" and "echo c"),
    whereas the old join glued them into the single command "echo a b echo c".
    """
    from temci.scripts import cli as cli_module
    seen = []
    monkeypatch.setattr(cli_module, "cli", lambda: seen.append(list(sys.argv)))
    monkeypatch.setattr(sys, "argv", ["temci", "short", "exec", "--", "echo a b", "echo c"])
    cli_module.cli_with_verb_arg_handling()
    assert seen == [["temci", "short", "exec", "echo a b", "echo c"]]


@pytest.mark.parametrize("args,expected", [
    # (a) the canonical failing case: 123456 ± 1234 → 2σ ≈ 2.5·10³ leaves the ones
    # digit within noise → 12(3).(456)k (pre-fix: "123.4560k", no parentheses at all)
    ("123456 1234", "12(3).(456)k"),
    # (b) the m-prefix inflation side: 67ms ± 7.8ms → 2σ ≈ 15.6ms also covers the
    # tens digit, so the honest default mode o rendering is (67) — the pre-fix
    # "6(7)" came from dividing the already relative dev by 1e-3 (116.4 instead of 7.8)
    ("0.067 0.0078", "(67).(000)m"),
    # (c) across the k boundary: 999 ± 10 → 2σ = 20 covers the tens digit
    ("999 10", "9(99).(000)"),
])
def test_format_parentheses_across_si_prefixes(args, expected):
    """temci format must place the significant-digit parentheses by the true ±2σ band."""
    from tests.utils import run_temci
    assert run_temci("format " + args).out.strip() == expected
