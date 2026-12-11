"""Tests for the command line subcommands that were not exercised before."""
import os

import temci.scripts.version
from tests.utils import run_temci


def test_version_command():
    result = run_temci("version")
    assert result.out.strip().split("\n")[-1] == temci.scripts.version.version


def test_clean_command(tmp_path):
    # 'clean' removes the temporary directory, so point it at an isolated path
    tmp_dir = str(tmp_path / "temci-tmp")
    os.makedirs(os.path.join(tmp_dir, "sub"))
    result = run_temci("clean", settings={"tmp_dir": tmp_dir})
    assert result.ret_code == 0
    if os.getenv("TEMCI_TEST_CMD", "0") == "1":
        # only the subprocess mode actually removes the directory
        assert not os.path.exists(tmp_dir)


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


def test_setup_command():
    # compiles the helper binaries in the temci scripts directory
    result = run_temci("setup")
    assert result.ret_code == 0


def test_short_shell_direct_invocation():
    # 'short shell' benchmarks the shell driver once
    result = run_temci("short shell true")
    assert result.ret_code == 0
