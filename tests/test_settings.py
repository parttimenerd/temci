"""
Tests related to the processing of settings
"""
import os
import shlex
import sys
import tempfile

import yaml
from click.testing import CliRunner

from tests.utils import run_temci
from temci.utils.settings import Settings


def test_config_not_ignored():
    """
    Issue "Config now seems to be ignored completely after type checking #62"
    """
    assert "3 single benchmarks" in run_temci("short exec ls", settings={"run": {"runs": 3}}).out


def _run_without_settings_injection(args: str, files: dict = None):
    """
    Runs the given temci command line in a temporary directory, without the
    `--settings settings.yaml` injection of `run_temci` — so the exact option
    order on the command line is preserved. Returns a `(result, settings)` tuple
    where `settings` is a copy of the `Settings().prefs` state right after the call.
    Like `tests.utils.run_temci_click` this snapshots the settings defaults BEFORE
    the call and restores from that snapshot afterwards, because `Settings.load_file`
    promotes loaded values into the type schemes defaults (`_set_default`).
    """
    from temci.scripts.cli import cli
    runner = CliRunner()
    prior = Settings().type_scheme.get_default().copy()
    with tempfile.TemporaryDirectory() as d:
        for name, content in (files or {}).items():
            with open(os.path.join(d, name), "w") as f:
                yaml.dump(content, f)
        prev_cwd, prev_argv = os.getcwd(), sys.argv
        os.chdir(d)
        sys.argv = shlex.split("temci " + args)
        try:
            result = runner.invoke(cli, shlex.split(args), catch_exceptions=True)
            settings = yaml.safe_load(yaml.dump(Settings().prefs))
        finally:
            os.chdir(prev_cwd)
            sys.argv = prev_argv
        Settings().load_from_dict(prior)
        assert result.exit_code == 0, repr((result.output, result.exception))
        return result, settings


def test_cli_settings_file_does_not_clobber_earlier_cli_flag():
    """
    Regression test (dossier §7.3.3): `CmdOption` callbacks fire in click parameter
    processing order, so `--runs 2` (given BEFORE `--settings`) ran first and the
    subsequent `Settings.load_file` of the `--settings` callback then reset
    `prefs` to the type-scheme defaults — discarding `run/runs = 2` and replacing it
    with the file's `run/runs`. Passing an explicit `--settings` file must merge
    without discarding already-parsed CLI options (CLI wins over the file, the file
    wins over the untouched defaults).
    """
    result, settings = _run_without_settings_injection(
        "short exec --runs 2 --settings custom.yaml ls",
        files={"custom.yaml": {"run": {"runs": 4}}})
    # the CLI flag keeps its effect (would be 4 with the mid-parse reset)
    assert settings["run"]["runs"] == 2
    assert settings["run"]["max_runs"] == 2 and settings["run"]["min_runs"] == 2
    assert "2 single benchmarks" in result.output, repr(result.output)


def test_cli_settings_file_applies_prefs_not_passed_on_cli():
    """
    Companion case to the one above: a pref that only the `--settings` file changes
    (and no CLI flag touches) must be applied by the file — the fix must not defer
    or drop the settings-file load itself.
    """
    result, settings = _run_without_settings_injection(
        "short exec --runs 2 --settings custom.yaml ls",
        files={"custom.yaml": {"run": {"runs": 4, "discarded_runs": 0}}})
    assert settings["run"]["runs"] == 2  # CLI flag wins
    assert settings["run"]["discarded_runs"] == 0  # file value survives
