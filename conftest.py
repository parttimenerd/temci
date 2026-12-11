from pathlib import Path


def pytest_ignore_collect(collection_path: Path):
    path = str(collection_path)
    return "misc" in path or "/doc/" in path or "library_init" in path or "cli" in path
