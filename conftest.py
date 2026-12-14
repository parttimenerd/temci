from pathlib import Path


def pytest_ignore_collect(collection_path: Path):
    path = str(collection_path)
    if "misc" in path or "/doc/" in path or "library_init" in path:
        return True
    # "cli" used to be matched as a substring of any path, which silently
    # excluded tests/test_cli_options.py from the whole suite; match the
    # modules whose doctests/imports should be skipped by file name instead
    return collection_path.name in ("cli.py", "click_helper.py")
