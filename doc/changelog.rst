Changelog
=========

0.8.6 (2026-12-11)
------------------
Usability round 2 (supersedes the same-day 0.8.0 git release):

* Fixed #153: duplicated click options from stacked decorators are gone
  (`--help` is clean; the pytest warning count dropped 2231 -> 0)
* Fixed #154: the csv reporter now emits measurements by default
  (`columns = ['description', 'all']`, `all` expands to every property's mean);
  `--csv_out file.csv` no longer requires a directory component
* `temci init example` writes a runnable example benchmark
* `temci run <file.yaml>` alias; `temci --version`; friendly errors instead of
  tracebacks for missing input/result files; getting-started pointers in the
  root `--help` epilog
* Packaging migrated from setup.py/setup.cfg to a single `pyproject.toml`
  (version stays in `temci/scripts/version.py`)

0.8.0 (revival, 2026-12-11)
---------------------------
Maintenance/revival release:

* Python floor raised to 3.12; CI matrix (Linux + macOS) runs 3.12 and the
  latest stable Python; parallel benchmarking fixed on both platforms
* Fixed #94: thread-safe ``rusage`` capture (no more class-level
  ``subprocess`` monkeypatching), independent run drivers per parallel worker,
  robust worker teardown, cpuset platform handling on macOS
* Fixed #136: per-block run progress output while benchmarking
* Fixed #137: fixed run counts now take precedence over adaptive bounds
* Fixed #138: failing program output (stdout/stderr, exit code) is now included
  in console and file reports
* New #70: per-block run settings validation (global-only keys like
  ``show_report`` in a ``run_config`` are rejected with a clear error) and
  per-block ``max_block_time``
* New #9: benchmarking until a target standard error of the mean is reached
  (``run/target_standard_error``/``run/target_property`` and per-block
  ``run_config`` equivalents)
* Dependency refresh: floors set to the current stable releases, the dormant
  ``fn``, ``wcwidth`` and ``unicodecsv`` dependencies removed completely,
  ``tests_require`` replaced by the ``test`` extra, CI pytest pin
* README rewritten as markdown with verified examples

0.8.5
-----
- add `disable_turbo_boost` plugin, supporting amd and intel cpus
- fix #133 (not re-enabling hyper threading properly)

0.8.4
-----
- Fix cpu set bug

0.8.3
-----
- add `--watch`: prints console report continuously
- improve progressbar
- `perf` runner works on NixOS
- use new click version (temci is installable via pip click again)

0.8.2
-----
- improve HTML2 reporter
  - fix typos
  - change "error" into "severe warning"
  - support disabling warnings alltogether
  - clean up duplicates
  - further improve the summary section
  - support zoomed out graphs (make this the default)
  - use local copy of all JS and CSS (no works offline)
- record some information on the execution environment
- don't build kernel modules by default
- remove meta analysis code

0.8.1
-----
- fixed minor issues
- add new runner capabilities like output parsing or rusage

0.8.0
-----
- removed the randomization features from the builder
- removed the html reporter (use the html2 reporter instead)
