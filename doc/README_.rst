temci
=====



*temci is a statistical benchmarking runner for the command line that executes programs repeatedly in a controlled environment, isolates CPUs via Linux cpusets, and produces hypothesis-tested reports for humans and CI.*

*temci* is `Lojban <https://en.wikipedia.org/wiki/Lojban>`__ for *time*.

Instead of guessing from a single ``time`` run whether a change actually regressed performance, run both versions in randomized order and let temci test the difference:

.. code:: console

    $ temci short exec \
        -d "sha256" "python3 -c 'import hashlib; hashlib.sha256(b\"x\" * 80_000_000).hexdigest()'" \
        -d "sha512" "python3 -c 'import hashlib; hashlib.sha512(b\"x\" * 80_000_000).hexdigest()'" \
        --runs 10
    $ temci report --properties "etime|utime|max_res_set"
    Report for single runs
    sha256               (   10 single benchmarks)
    	 etime       mean =       60.00000m, deviation =    0.00000%
    	 max_res_set mean =       95.(194)k, deviation =    0.07855%
    	 utime       mean =       40.00000m, deviation =    0.00000%

    sha512               (   10 single benchmarks)
    	 etime       mean =       80.00000m, deviation =    0.00000%
    	 max_res_set mean =       95.1(70)k, deviation =    0.04477%
    	 utime       mean =       60.00000m, deviation =    0.00000%

    Equal program blocks
    	 sha256  ⟷   sha512
    		 max_res_set confidence =   41%, speed up =      0.03%

    Unequal program blocks
    	 sha256  ⟷   sha512
    		 etime       confidence =  100%, speed up =    -33.33%
    		 utime       confidence =  100%, speed up =    -50.00%


Memory footprint (``max_res_set``) is statistically indistinguishable (``Equal``), while wall time (``etime``) and user CPU time (``utime``) regressed by ``33.33%`` and ``50.00%`` at ``100%`` confidence (``Unequal``). Notice *``95.(194)k``*: temci automatically wraps digits within the ``±2σ`` noise floor in parentheses (a ``95194 kB`` RSS mean of which only the whole kilobyte digits stayed stable across the ``10`` runs).

To see every property as a ratio against a chosen baseline (plus the geometric mean across properties), pass ``--console_baseline``:

.. code:: console

    $ temci report --properties "etime|utime|max_res_set" --console_baseline "sha256"
    ... # [trimmed: Report for single runs]
    sha512               (   10) with baseline sha256               (   10)
    	 etime       mean =      133.33333%, confidence =  100%, dev =    0.00000%,    0.00000%
    	 max_res_set mean =       99.9(75)%, confidence =   41%, dev =    0.04477%,    0.07855%
    	 utime       mean =      150.00000%, confidence =  100%, dev =    0.00000%,    0.00000%
    geometric mean of relative mean =        125.982%, std dev =        118.580%
    ... # [trimmed: Equal / Unequal program blocks]


30 seconds to your first measurement
------------------------------------


Compare any two shell commands directly with ``temci short exec`` — no configuration file required:

.. code:: console

    $ temci short exec \
        -d "json.dumps"   "python3 -c 'import json; json.dumps(list(range(1_000_000)))'" \
        -d "pickle.dumps" "python3 -c 'import pickle; pickle.dumps(list(range(1_000_000)))'" \
        --runs 10
    Make the 1 discarded benchmark
    Discarded benchmark 1 out of 1
    Benchmark 1 out of 10
    ... # [trimmed: Benchmarks 2..9]
    Benchmark 10 out of 10
    Report for single runs
    json.dumps           (   10 single benchmarks)
    	 etime         mean =     (71).(000)m, deviation =    4.22535%
    	 max_res_set   mean =       63.44960k, deviation =    0.15096%
    	 stime         mean =       10.00000m, deviation =    0.00000%
    	 utime         mean =         50.000m, deviation =    0.00000%
    ... # [trimmed: zero avg_mem_usage/avg_res_set lines]
    pickle.dumps         (   10 single benchmarks)
    	 etime         mean =     5(5).(000)m, deviation =   27.27273%
    	 max_res_set   mean =       60.70720k, deviation =    0.16451%
    	 stime         mean =     1(1).(000)m, deviation =   27.27273%
    	 utime         mean =     3(1).(000)m, deviation =    9.67742%


Every run writes ``run_output.yaml`` with the raw observations. Run ``temci report`` (which reads ``run_output.yaml`` by default) to evaluate the pairwise hypothesis tests:

.. code:: console

    $ temci report --properties "etime|utime|max_res_set"
    ... # [trimmed: Report for single runs]
    Unequal program blocks
    	 json.dumps  ⟷   pickle.dumps
    		 etime       confidence =   99%, speed up =     22.54%
    		 max_res_set confidence =  100%, speed up =      4.32%
    		 utime       confidence =  100%, speed up =     38.00%


Prefer starting from a ready-made YAML config? Generate and run a starter file in two commands:

.. code:: console

    $ temci init example
    Wrote example.yaml. Benchmark it via: temci run example.yaml
    $ temci run example.yaml


What is behind those numbers?
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^


| Property | Meaning |
| :--- | :--- |
| ``etime`` | Elapsed wall-clock time per run (seconds) |
| ``utime`` / ``stime`` | User and kernel CPU time (seconds) |
| ``max_res_set`` | Peak resident set size (kilobytes) |
| ``avg_mem_usage`` / ``avg_res_set`` | Average total and resident memory usage (kilobytes) |
| ``__ov-time`` | Measurement wrapper overhead (recorded in ``run_output.yaml``, hidden in reports by default) |

* *SI prefixes and significant-digit parentheses*: ``m`` = milli (``10^-3``), ``k`` = kilo (``10^3``), ``M`` = mega (``10^6``). Digits inside parentheses lie within the order of magnitude of ``2 * std_dev``: ``temci format 12.94 0.03`` prints ``12.9(40)`` (``12.9`` is stable across runs while the hundredths digit fluctuates), and ``temci format 123456 1234`` formats raw numbers the same way — ``12(3).(456)k``, because with a ``±1234`` deviation the ones digit of ``123456`` is already noise.
* *Statistical testers and explicit uncertainty band*: temci tests every pair of blocks with Student's/Welch's ``t``-test by default (``--tester t``), or Kolmogorov-Smirnov (``--tester ks``) / Anderson-Darling (``--tester anderson``), against ``--uncertainty_range 0.05 0.15``. Pairs with ``p < 0.05`` land in *``Unequal program blocks``*, ``p > 0.15`` in *``Equal program blocks``*, and ``0.05 <= p <= 0.15`` in *``Uncertain program blocks``* (an explicit "no conclusion yet — run more samples" verdict). Pairs whose test is undefined (e.g. zero-variance data) are uncertain too, and print ``–`` for the confidence instead of a ``nan%``.
* *``speed up``*: for a pair ``A ⟷ B``, computed as ``(mean(A) - mean(B)) / mean(A)``. A positive value (``+22.54%``) means ``B`` is faster/smaller than ``A``; a negative value (``-33.33%``) means ``B`` is slower/larger than ``A`` (a regression when ``A`` is your baseline).

The ``Uncertain`` verdict and the ``–`` placeholder, live — this dataset is fully deterministic: both blocks emit the same parsed constant, so the comparison has zero variance and no test can conclude anything:

.. code:: yaml

    # uncertain.yaml
    - attributes:
        description: hash v1
      run_config: {run_cmd: "printf 'collisions: 7\\n'", parse_output: true, min_runs: 3, max_runs: 3}
    - attributes:
        description: hash v2
      run_config: {run_cmd: "printf 'collisions: 7\\n'", parse_output: true, min_runs: 3, max_runs: 3}


.. code:: console

    $ temci run uncertain.yaml --discarded_runs 0 --no-shuffle
    $ temci report --properties collisions
    ... # [trimmed: Report for single runs]
    Uncertain program blocks
    	 hash v1  ⟷   hash v2
    		 collisions confidence =     –, speed up =      0.00%


A real benchmark: adaptive SEM stopping, timeouts, and custom metrics
---------------------------------------------------------------------


For repeatable benchmarks, declare program blocks in a YAML file (``bench.yaml``). Here we compare ``gzip -6`` (default) against ``gzip -1`` (fast) on a 42 MB JSONL log file (``logs.jsonl``), combining three features:

1. *``target_standard_error``* + *``target_property``*: instead of picking a fixed run count, tell temci to keep running each block until the standard error of the mean (``SEM = stdev / sqrt(n)``) of ``etime`` drops to ``0.002`` seconds (``2 ms``), bounded by ``min_runs: 4`` and ``max_runs: 15``.
2. *Per-block ``max_block_time``*: cap each single execution at ``"5s"`` so a hung command times out cleanly instead of stalling CI.
3. *``parse_output: true``*: parse ``key: value`` YAML lines from the benchmarked command's stdout (``compressed_bytes``) alongside wall time, CPU time, and RSS.

Create ``bench.yaml``:

.. code:: yaml

    - attributes:
        description: gzip -6 (default)
      run_config:
        run_cmd: "printf 'compressed_bytes: %s\\n' $(gzip -6 -c logs.jsonl | wc -c)"
        parse_output: true
        min_runs: 4
        max_runs: 15
        max_block_time: "5s"
        target_property: etime
        target_standard_error: 0.002

    - attributes:
        description: gzip -1 (fast)
      run_config:
        run_cmd: "printf 'compressed_bytes: %s\\n' $(gzip -1 -c logs.jsonl | wc -c)"
        parse_output: true
        min_runs: 4
        max_runs: 15
        max_block_time: "5s"
        target_property: etime
        target_standard_error: 0.002


Generate the 42 MB test payload and run ``temci run bench.yaml``:

.. code:: console

    $ python3 -c 'open("logs.jsonl", "w").writelines(f"{{\"id\": {i}, \"user\": \"user_{i%997}\", \"event\": \"click\", \"latency_ms\": {(i*37)%500}}}\n" for i in range(600_000))'
    $ temci run bench.yaml
    Make the 1 discarded benchmark
    Discarded benchmark 1 out of 1
    Benchmark 1 out of 4 to 15
    ... # [trimmed: Benchmarks 2..6]
    Benchmark 7 out of 4 to 15
    Report for single runs
    gzip -6 (default)    (    7 single benchmarks)
    	 compressed_bytes mean =          4.535M, deviation =    0.00000%
    	 etime            mean =    1(62).(857)m, deviation =    2.77393%
    	 max_res_set      mean =        2.37943k, deviation =    0.30377%
    	 stime            mean =      (7).(143)m, deviation =   63.24555%
    	 utime            mean =        140.000m, deviation =    0.00000%
    ... # [trimmed: zero avg_mem_usage/avg_res_set lines]
    gzip -1 (fast)       (    4 single benchmarks)
    	 compressed_bytes mean =          5.278M, deviation =    0.00000%
    	 etime            mean =         80.000m, deviation =    0.00000%
    	 max_res_set      mean =        2.38400k, deviation =    0.47457%
    	 stime            mean =      (2).(500)m, deviation =  173.20508%
    	 utime            mean =         70.000m, deviation =    0.00000%


Notice how each block stopped as soon as its own precision target was met:
* ``gzip -1 (fast)`` had zero ``etime`` jitter at ``80.000m``, so its SEM was ``0 <= 0.002`` right after ``min_runs: 4`` — temci stopped scheduling it after *4 single benchmarks*.
* ``gzip -6 (default)`` had ``2.77%`` deviation (``1(62).(857)m``), so temci continued running only that block until round *7*, when ``stdev / sqrt(7)`` dropped below ``2 ms``, stopping well before ``max_runs: 15``.

Now inspect the pairwise comparison report:

.. code:: console

    $ temci report --properties "etime|utime|max_res_set|compressed_bytes"
    ... # [trimmed: Report for single runs]
    Equal program blocks
    	 gzip -6 (default)  ⟷   gzip -1 (fast)
    		 max_res_set      confidence =   36%, speed up =     -0.19%

    Unequal program blocks
    	 gzip -6 (default)  ⟷   gzip -1 (fast)
    		 compressed_bytes confidence =  100%, speed up =    -16.38%
    		 etime            confidence =  100%, speed up =     50.88%
    		 utime            confidence =  100%, speed up =     50.00%


The trade-off is quantified in one view: ``gzip -1`` cuts wall time by *50.88%* (``162.9 ms`` → ``80.0 ms``), keeps RSS unchanged (``Equal``), and increases compressed output size by *16.38%* (``4.535 MB`` → ``5.278 MB``, reported as ``-16.38%`` because lower is better).

Why temci feels good in practice
--------------------------------


Discarded warm-up runs and randomized execution
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

By default, temci runs *1 discarded warm-up iteration* per block (``--discarded_runs 1``) before recording data and *shuffles block execution order* (``--shuffle``) in every round so cold caches and background drift do not bias one candidate (pass ``--no-shuffle`` when you need deterministic execution order; use ``--watch`` for a live-updating console report while runs progress).

Linux cpuset isolation and parallel execution
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

On Linux with root privileges, ``--preset usable`` activates environment-stabilizing plugins (``cpuset``, ``cpu_governor``, ``disable_swap``, ``sync``, ``nice``, ``disable_aslr``, ``disable_ht``, ``disable_turbo_boost``) — moving the rest of the OS onto a base cpuset, pinning the benchmark to dedicated cores, and restoring the system on teardown (``sudo temci short exec "./my_binary --bench" --runs 20 --preset usable``). Without root or on macOS, temci continues cleanly with an explicit warning (``The following plugins are disabled because they need root privileges (consider using --sudo): cpuset`` or ``CPUSet pinning is not supported on macOS; continuing without CPU pinning.``).

On multi-core machines, benchmark blocks concurrently across worker processes with ``--cpuset_parallel N`` (or ``-1`` to size automatically across cores; real run on a 128-CPU Ubuntu machine):

.. code:: console

    $ temci short exec \
        -d "zstd -3" "zstd -3 -c logs.jsonl > /dev/null" \
        -d "gzip -6" "gzip -6 -c logs.jsonl > /dev/null" \
        --runs 10 --cpuset_parallel 2
    Make the 1 discarded benchmark
    Discarded benchmark 1 out of 1
    [2026-12-11 16:43:01,928] Using 2 parallel processes to benchmark.
    Benchmark 1 out of 10
    ... # [trimmed: Benchmarks 2..9]
    Benchmark 10 out of 10
    Report for single runs
    zstd -3              (   10 single benchmarks)
    	 etime         mean =       30.00000m, deviation =    0.00000%
    	 max_res_set   mean =        33.5384k, deviation =    1.92063%
    	 utime         mean =     3(6).(000)m, deviation =   13.60828%
    ... # [trimmed: zero avg_mem_usage/avg_res_set/stime lines]
    gzip -6              (   10 single benchmarks)
    	 etime         mean =      160.00000m, deviation =    0.00000%
    	 max_res_set   mean =         1.0628k, deviation =    2.10932%
    	 utime         mean =    1(54).(000)m, deviation =    3.18116%


Benchmarking self-timed harnesses (`--runner output`)
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

If your benchmark already measures its own internal metrics, use ``--runner output`` (or ``runner: output`` in YAML) and emit ``key: value`` lines on stdout:

.. code:: console

    $ temci short exec --runner output \
        -d "v1" "python3 -c 'import time; t0=time.perf_counter(); sum(range(2_000_000)); dt=time.perf_counter()-t0; print(f\"latency_ms: {dt*1000:.2f}\nthroughput_mops: {2.0/dt:.2f}\")'" \
        -d "v2" "python3 -c 'import time; t0=time.perf_counter(); sum(x for x in range(2_000_000)); dt=time.perf_counter()-t0; print(f\"latency_ms: {dt*1000:.2f}\nthroughput_mops: {2.0/dt:.2f}\")'" \
        --runs 5
    $ temci report
    Report for single runs
    v1                   (    5 single benchmarks)
    	 latency_ms      mean =        12.9(40), deviation =    0.91830%
    	 throughput_mops mean =       154.5(70), deviation =    0.90254%

    v2                   (    5 single benchmarks)
    	 latency_ms      mean =        36.6(12), deviation =    0.59501%
    	 throughput_mops mean =        54.6(30), deviation =    0.59765%

    Unequal program blocks
    	 v1  ⟷   v2
    		 latency_ms      confidence =  100%, speed up =   -182.94%
    		 throughput_mops confidence =  100%, speed up =     64.66%


Machine-readable outputs for CI and trend tracking
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Export any ``run_output.yaml`` to CSV, `VelCom <https://github.com/IPDSnelting/velcom>`__ JSON, CodeSpeed, or interactive HTML5 without re-running the benchmark:

.. code:: console

    $ temci report --reporter csv --properties "etime|utime|max_res_set|compressed_bytes"
    description,compressed_bytes[mean],etime[mean],max_res_set[mean],utime[mean]
    gzip -6 (default),4534597.000,0.16286,2379.429,0.140
    gzip -1 (fast),5277564.000,0.080,2384.000,0.070

    $ temci report --reporter velcom --properties "etime|compressed_bytes" --velcom_out ci-results.json
    $ head -c 160 ci-results.json
    {"gzip -6 (default)": {"compressed_bytes": {"values": [4534597.0, 4534597.0, 4534597.0, 4534597.0, 4534597.0, 4534597.0, 4534597.0], "unit": "compressed_bytes"

    $ temci report run_output.yaml --reporter html2 --html2_out report_dir
    [2026-12-11 16:42:46,993] Wrote report into report_dir/report.html
    ... # [trimmed: SVG boxplot/histogram generation logs]


Drop it into a GitHub Actions workflow to gate PRs (temci exits ``0`` on success, ``1`` if a benchmarked command fails or times out, ``255`` on configuration errors):

.. code:: yaml

    - name: Run benchmarks and export CI metrics
      run: |
        temci run bench.yaml
        temci report --properties "etime|utime|max_res_set"
        temci report --reporter velcom --velcom_out ci-results.json


Other runners and self-documenting config helpers
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

* *Runners (``--runner`` / ``run_config.runner``)*: beyond ``time`` (default GNU ``time``) and ``output`` (YAML stdout), temci ships ``rusage`` (``getrusage(2)`` C helper built via ``temci setup``), ``perf_stat`` (Linux ``perf stat`` hardware counters), and ``spec`` / ``spec.py`` (extracts values from SPEC-style YAML result files via ``get(".path")`` expressions — see ```examples/spec_like.exec.yaml`` <examples/spec_like.exec.yaml>`__).
* *Self-documenting config generators and tuned shell*:
  ```sh
  temci init example                       # write a runnable example.yaml
  temci init run_config                    # write a commented run_config.yaml template
  temci init settings                      # dump live defaults into a commented temci.yaml
  sudo temci short shell --preset usable   # open an interactive shell inside the tuned environment
  ```

Install
-------


Requires *Python >= 3.12*.

.. code:: console

    uv tool install "temci @ git+https://github.com/parttimenerd/temci"
    # or with pip:
    pip install "temci @ git+https://github.com/parttimenerd/temci"


[!NOTE]
PyPI still serves the pre-revival ``0.8.5``. Until it is yanked in the PyPI admin UI, ``pip install temci`` resolves to that old build (semver-wise ``0.8.5 > 0.8.0``), so install the revived release from git as shown above — or grab the wheel from the `GitHub release <https://github.com/parttimenerd/temci/releases>`__ and ``pip install temci==0.8.0`` once it is uploaded to PyPI. The git/wheel build carries Python 3.12+ support, ``temci run`` / ``temci init example``, per-block ``max_block_time``, ``target_standard_error``, and parallel runner fixes.

Platform support
^^^^^^^^^^^^^^^^


* *Linux*: full support, including ``cpuset`` core isolation, ``perf_stat``, and ``/proc`` + ``/sys`` tuning plugins (most tuning plugins require root). Requires GNU ``time`` (``apt install time``).
* *macOS*: full support for benchmarking, parallel workers, and reporting; Linux-only plugins (``cpuset``, ``cpu_governor``, etc.) degrade cleanly with a warning. Install GNU time via Homebrew (``brew install gnu-time``).
* *Windows*: unsupported.

Shell completion
^^^^^^^^^^^^^^^^


.. code:: console

    . `temci_completion bash`   # or: . `temci_completion zsh`


Documentation, contributing, and license
----------------------------------------


* *Documentation*: `temci.readthedocs.org <https://temci.readthedocs.org>`__ (```temci exec`` <temci_exec.html>`__, ```temci report`` <temci_report.html>`__) and ```doc/`` <doc/>`__ in this repository.
* *Contributing*: bug reports and pull requests are welcome at `github.com/parttimenerd/temci/issues <https://github.com/parttimenerd/temci/issues>`__. Run the test suite via ``uv run --python 3.12 --isolated --with-editable . --with pytest ./test.sh`` (add ``TEMCI_TEST_CMD=1`` for subprocess CLI tests).
* *License*: GPLv3 — see `LICENSE <LICENSE>`__.

