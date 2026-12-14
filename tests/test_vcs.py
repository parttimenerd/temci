"""
Tests for the git VCS driver branch handling.
"""
import subprocess

import pytest

from temci.utils.vcs import GitDriver, VCSError


@pytest.fixture
def repo(tmp_path):
    def git(*args):
        subprocess.run(["git", *args], cwd=tmp_path, check=True, capture_output=True)
    git("init", "-q", "-b", "main")
    git("-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "--allow-empty", "-m", "init")
    git("branch", "feature")
    return tmp_path


def test_valid_branches_are_names_only(repo):
    assert sorted(GitDriver(str(repo)).get_valid_branches()) == ["feature", "main"]


def test_set_branch_accepts_existing_and_rejects_prefixes(repo):
    driver = GitDriver(str(repo))
    driver.set_branch("feature")
    assert driver.get_branch() == "feature"
    with pytest.raises(VCSError):
        driver.set_branch("feat")  # substring of an existing branch, but no branch
