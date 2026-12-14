Changelog
=========

0.9.0 (revival, 2026-12-14)
---------------------------
Maintenance/revival release. Released as 0.9.0 because PyPI already carries
0.8.1–0.8.5 (pre-revival) and the Python floor changed; the briefly pushed
``0.8.0`` git tag of this work is superseded and unrelated to the historical
0.8.0 release below:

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
* Fixed #153: duplicated click options from stacked decorators are gone
  (``--help`` is clean)
* Fixed #154: the csv reporter emits measurements by default
  (``columns = ['description', 'all']``); ``--csv_out file.csv`` no longer
  requires a directory component
* ``temci init example`` writes a runnable example benchmark; ``temci run
  <file.yaml>`` alias; ``temci --version``; friendly errors instead of
  tracebacks for missing input/result files
* Packaging migrated from setup.py/setup.cfg to a single ``pyproject.toml``
  (version stays in ``temci/scripts/version.py``)
* Fixed #155: reports no longer print ``nan%``/``±inf`` artifacts for
  zero-variance or zero-mean properties — a significant-digit placeholder
  (``–``) marks undefined relative means, confidences and geometric means
  in console and HTML reports (also fixes bogus stat warnings and the
  crashing number renderer edges for huge/tiny values)
* Fixed: the ``anderson`` tester reported every comparison as "equal"
  (percent-vs-fraction scale bug against modern scipy) and crashed on
  constant samples; it now gives sane verdicts and "cannot tell" placeholders.
  **Behavior change to be aware of:** Anderson-Darling comparisons always
  produced "Equal program blocks" before this fix, so re-reporting old
  ``run_output.yaml`` files with ``--tester anderson`` can yield different
  (now statistically meaningful) Equal/Uncertain/Unequal verdicts than the
  reports users previously trusted
* Fixed: ``--console_baseline_position after``/``both`` compared only the last
  block of a cluster; ``instead`` crashed with an UnboundLocalError
* Fixed: missing runner tools (perf, rusage helper, GNU time) abort with a
  real "Benchmarking aborted: …" message instead of a misleading
  "KeyboardInterrupt. Cleaned up everything."
* Fixed: filters that select nothing fail loudly with exit 255 and the list of
  available names: ``--console_baseline`` no-match, ``--properties`` no-match,
  ``--included_blocks`` no-match (exec and report); invalid regexes in these
  filters no longer produce ``re.error`` tracebacks
* Fixed: csv reporter robustness — empty ``--csv_columns`` (IndexError),
  unknown attributes/properties (KeyError/SyntaxError tracebacks) now give
  clean errors; unknown property names list the available ones
* Fixed: ``temci completion bash`` help said "for zsh"; ``temci format``
  accepts negative numbers; progress labels are grammatical
  ("Benchmark 1 time", "Make the 1 discarded benchmark")
* Config-type errors exit with 255 (temci failed), reserving exit 1 for
  benchmarked program failures as documented

* Fixed: ``temci format --`` arguments were glued into a single argv entry, so
  ``temci format -- -5000 400`` failed; the trailing arguments are passed
  through separately now (and ``--settings``/``--config`` are processed before
  all other options, so a settings file no longer clobbers CLI flags given
  earlier on the command line)
* Fixed: ``--included_blocks`` numeric ids now work for ``temci report`` too:
  a run data block's id is its index among the program blocks of the stored
  run output yaml (ids are positional there), previously only descriptions
  and tags matched when reporting from a file
* Fixed: the significant-digit parentheses of ``FNumber``/``fnumber`` had
  mixed-up deviation units — an absolute deviation was converted to a
  relative one and then scaled a second time by the SI prefix factor, wrongly
  suppressing parentheses for ``k``-prefixed values (``temci format 123456
  1234`` printed ``123.4560k``) and inflating the deviation for ``m``-prefixed
  ones. **Behavior change to be aware of:** the deviation is kept absolute in
  the unit of the number end to end now, so previously under-marked (or
  over-marked) digits in existing ``run_output.yaml`` re-reports can shift —
  e.g. ``temci format 123456 1234`` correctly prints ``12(3).(456)k``
* Fixed: the output ``validator`` (``expected_output``,
  ``expected_output_contains``, ``unexpected_output_contains`` and the
  ``err`` variants) crashed with ``TypeError`` on any failed check, and
  ``expected_output`` was inverted (it failed on matching output); failed
  checks now report a proper program error listing all problems
* Fixed: git branch handling (``get_valid_branches`` included ``*``,
  ``set_branch`` accepted branch-name substrings), a garbled cpu governor
  error message, and a missing space between html2 popover attributes
* Releases are published from a tag push by a GitHub workflow using PyPI
  Trusted Publishing (with attestations); SPDX ``license`` metadata
* Repo hygiene: the compiled ``rusage`` helper binary and a stray
  ``run_output.yaml`` are no longer tracked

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
