"""Regression tests for the package metadata and installation requirements."""
import ast
from pathlib import Path


def _setup_keyword(name: str):
    setup_path = Path(__file__).resolve().parents[1] / "setup.py"
    tree = ast.parse(setup_path.read_text(encoding="utf-8"), filename=str(setup_path))
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "setup":
            for keyword in node.keywords:
                if keyword.arg == name:
                    return ast.literal_eval(keyword.value)
    raise AssertionError("setup() has no {!r} keyword".format(name))


def test_install_has_no_stale_dependencies_issue_142():
    """Dormant dependencies (fn, wcwidth, unicodecsv) are never installed by temci."""
    deps = _setup_keyword("install_requires")
    for name in ("fn", "wcwidth", "unicodecsv"):
        assert name not in deps, "{} is not imported anywhere in temci".format(name)


def test_python_requirements():
    assert _setup_keyword("python_requires") == ">=3.12"
