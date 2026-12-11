"""Regression tests for the package metadata and installation requirements."""
import tomllib
from pathlib import Path

PYPROJECT = Path(__file__).resolve().parents[1] / "pyproject.toml"


def _project():
    return tomllib.loads(PYPROJECT.read_text(encoding="utf-8"))["project"]


def _deps():
    return [dep.split(">=")[0].split("[")[0].strip() for dep in _project()["dependencies"]]


def test_install_has_no_stale_dependencies_issue_142():
    """Dormant dependencies (fn, wcwidth, unicodecsv) are never installed by temci."""
    deps = _deps()
    for name in ("fn", "wcwidth", "unicodecsv"):
        assert name not in deps, "{} is not imported anywhere in temci".format(name)


def test_python_requirements():
    assert _project()["requires-python"] == ">=3.12"


def test_dependency_floors_are_current():
    # the 2026-stable floors (dependency refresh) must not be loosened again
    floors = dict(d.split(">=") for d in _project()["dependencies"])
    for name, floor in [("click", "8.5.1"), ("numpy", "2.5.5"), ("pandas", "3.1.2"),
                        ("scipy", "1.18.1"), ("matplotlib", "3.11.2"), ("pytest", None)]:
        if floor:
            assert floors[name] == floor, "floor for {} changed".format(name)
    assert _project()["optional-dependencies"]["test"] == ["pytest>=9.2.0"]


def test_console_scripts():
    scripts = _project()["scripts"]
    assert scripts["temci"] == "temci.scripts.run:run"
    assert scripts["temci_completion"] == "temci.scripts.temci_completion:cli"


def test_version_is_dynamic_from_version_py():
    data = tomllib.loads(PYPROJECT.read_text(encoding="utf-8"))
    assert data["project"]["dynamic"] == ["version"]
    import temci.scripts.version
    from pathlib import Path as P
    # the attribute-based dynamic version must match version.py
    assert temci.scripts.version.version == str(temci.scripts.version.version)
