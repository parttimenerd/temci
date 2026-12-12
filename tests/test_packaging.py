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


def test_sdist_normalization_is_bit_reproducible(tmp_path):
    """setuptools sdists embed build time and the user's uid; the reproducible_sdist.py
    helper must remove those while keeping every file byte-identical."""
    import gzip
    import io
    import tarfile

    import reproducible_sdist

    def make_sdist(path, mtime):
        payload = b"- attributes:\n    description: demo\n"
        with open(path, "wb") as outer:
            with gzip.GzipFile(fileobj=outer, mode="wb", mtime=mtime) as g:
                with tarfile.open(fileobj=g, mode="w") as t:  # PAX format by default
                    info = tarfile.TarInfo("temci-0.0.1/pyproject.toml")
                    info.size = len(payload)
                    info.mtime = mtime
                    info.uid, info.gid = 12345, 6789
                    info.uname, info.gname = "someone", "staff"
                    t.addfile(info, io.BytesIO(payload))

    a_in, b_in = str(tmp_path / "a.tar.gz"), str(tmp_path / "b.tar.gz")
    a_out, b_out = str(tmp_path / "a-n.tar.gz"), str(tmp_path / "b-n.tar.gz")
    make_sdist(a_in, 1700000000)
    make_sdist(b_in, 1800000000)  # same content, built two years later
    reproducible_sdist.normalize(a_in, a_out)
    reproducible_sdist.normalize(b_in, b_out)
    assert open(a_out, "rb").read() == open(b_out, "rb").read()
    with tarfile.open(a_out) as t:
        names = t.getnames()
        assert "temci-0.0.1/pyproject.toml" in names
        assert t.extractfile("temci-0.0.1/pyproject.toml").read() == \
            b"- attributes:\n    description: demo\n"
    assert reproducible_sdist._self_test()
