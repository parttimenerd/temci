# temci

[![build and test](https://github.com/parttimenerd/temci/actions/workflows/test.yml/badge.svg)](https://github.com/parttimenerd/temci/actions/workflows/test.yml)
[![PyPI version](https://badge.fury.io/py/temci.svg)](https://badge.fury.io/py/temci)
[![docs](https://readthedocs.org/projects/temci/badge/?version=latest&style=flat)](https://temci.readthedocs.org)

**temci benchmarks programs the way a good scientist runs an experiment: many
repeats, a controlled environment, and a statistical verdict instead of a
single stopwatch reading.** It measures wall time and (optionally) hardware
counters, cache misses or the program's own output values; pins cores via
cpusets; detects whether two programs *actually* differ; and exports reports
for the terminal, HTML, CSV, CodeSpeed or [VelCom](https://github.com/IPDSnelting/velcom)
so you can track regressions in CI.

*temci* is [lojban](https://en.wikipedia.org/wiki/Lojban) for *time*.

## 10-second quickstart

```sh
pip install "temci @ git+https://github.com/parttimenerd/temci"   # or: pip install temci (see Install)
mkdir bench && cd bench

cat > block.yaml <<'EOF'
- attributes:
    description: sleep 10ms
  run_config:
    run_cmd: sleep 0.01
    min_runs: 2
    max_runs: 5
- attributes:
    description: sleep 20ms
  run_config:
    run_cmd: sleep 0.02
    min_runs: 2
    max_runs: 5
EOF

temci run block.yaml --discarded_runs 0
```

Real output (macOS, Apple Silicon):

```
Benchmark 2 to 5 times
Benchmark 1 out of 2 to 5
Benchmark 2 out of 2 to 5
Benchmark 3 out of 2 to 5
Benchmark 4 out of 2 to 5
Benchmark 5 out of 2 to 5
Report for single runs
sleep 10ms           (    5 single benchmarks)
	 etime         mean =         10.000m, deviation =    0.00000%
	 max_res_set   mean =          1.040k, deviation =    0.00000%
	 ...

sleep 20ms           (    5 single benchmarks)
	 etime         mean =     2(2).(000)m, deviation =   18.18182%
	 ...
```

This wrote `run_output.yaml` containing every measurement. Look at it again,
in more detail, with a report:

```sh
$ temci report run_output.yaml --properties etime
Report for single runs
sleep 10ms           (    5 single benchmarks)
	 etime mean =         10.000m, deviation =    0.00000%

sleep 20ms           (    5 single benchmarks)
	 etime mean =     2(8).(000)m, deviation =   26.72612%

Unequal program blocks
	 sleep 10ms  ⟷   sleep 20ms
		 etime confidence =  100%, speed up =   -180.00%
```

## Install

Requires **Python >= 3.12** (CI gates 3.12 and the latest stable Python).

```sh
pip install temci         # note: PyPI currently serves 0.8.5 (pre-revival); see below
pipx install temci        # or uv tool install temci
```

> **Version note:** the 0.8.0 *git* release is the maintained, tested codebase
> (2026). PyPI's 0.8.5 predates the revival — until new files are uploaded,
> install from git for the features described here (per-block `max_block_time`,
> `target_standard_error`, macOS/parallel fixes):
> `pip install "temci @ git+https://github.com/parttimenerd/temci"`

### Platform support

* **Linux**: full support — cpuset-based CPU pinning and all environment
  plugins (`/proc` and `/sys` based, most need root)
* **macOS**: benchmarking, reporting and parallel runs work. cpuset pinning and
  Linux-only plugins degrade with a warning. Install GNU time via
  `brew install gnu-time` (the default runner needs it)
* **Windows**: not supported

## Reading the output

`temci run`/`temci exec` produce a `run_output.yaml` with one entry per
program block containing all raw measurements, plus a `property_descriptions`
entry explaining them:

* `etime` — elapsed real (wall clock) time of a run
* `utime`/`stime` — user/kernel CPU time
* `max_res_set` — maximum resident set size in K
* `avg_mem_usage`/`avg_res_set` — average memory usage in K
* `__ov-time` — overhead of the measurement itself

In reports, numbers are printed as `mean (deviation)`. The deviation is relative
(`12.3%`), or absolute in parentheses (`2(8).(000)m` = mean 28, dev 8, unit m
= milli). "Unequal program blocks" pairs are statistically significant
differences (the configured tester's p-value left `stats.uncertainty_range`,
0.05–0.15 by default); "Uncertain" means more runs are needed; "Equal" means
no significant difference was found. The *speed up* is relative to the second
block.

## Common tasks

### Compare two binaries

```sh
temci short exec "./prog_v1 --work" "./prog_v2 --work" --runs 10
```

(`short exec` benchmarks shell commands directly, no YAML file needed;
`--runs N` fixes the run count; add `--watch` for a live updating report.)

### Get a stable environment (Linux, root)

```sh
sudo temci short exec "make -j" --runs 5 --preset usable
```

`--preset usable` enables the sane default plugins:
`cpu_governor, disable_swap, sync, nice, disable_aslr, disable_ht, cpuset,
disable_turbo_boost` — pinning benchmarks to dedicated cores via cpusets,
performance governor, no swapping, etc. Individual plugins are toggleable
(`--nice/--no-nice`, `--cpuset/--no-cpuset`, …); see
[the plugins section](https://temci.readthedocs.io/en/latest/temci_exec.html#plugins).
Run parallel benchmarking on multi-core machines with `--cpuset_parallel N`
(or `-1` to auto-size; needs cpusets/root on Linux).

### Track a regression in CI

Run the benchmark in CI and commit the baseline result file; then report the
comparison. With the console reporter, a *changed* baseline is visible
immediately; the **velcom** reporter speaks the VelCom benchmark repository
protocol:

```sh
$ temci report run_output.yaml --reporter velcom | head -c 150
{"sleep 10ms": {"avg_mem_usage": {"values": [0.0, 0.0, 0.0, 0.0, 0.0], "unit": "avg_mem_usage", "interp
```

Pipe it to `--velcom_out ci-results.json` in CI and import into a
[VelCom server](https://github.com/IPDSnelting/velcom) for long-term graphs.
Exit code is `0` on success, `1` if a benchmarked program failed, `255` on
temci errors — easy to gate on.

### Stop when the estimate is precise enough (SEM target)

Instead of guessing a run count, ask temci to benchmark until the standard
error of the mean of a property is small enough:

```sh
$ temci exec sem.yaml --discarded_runs 0
Benchmark 2 to 10 times
Benchmark 1 out of 2 to 10
Benchmark 2 out of 2 to 10
```

with `sem.yaml` being:

```yaml
- attributes:
    description: gzip
  run_config:
    run_cmd: gzip -c data.bin > /dev/null
    min_runs: 2
    max_runs: 10
    target_property: etime    # the property to stabilize (default: etime)
    target_standard_error: 0.01   # stop when SEM(etime) <= 10ms
```

Here two runs sufficed (SEM 0.005 <= 0.01); `min_runs` and `max_runs` are
always respected, and a fixed `--runs N` takes precedence. Globally:
`--target_standard_error 0.5 --target_property etime`.

### HTML5 reports

```sh
temci report run_output.yaml --reporter html2 --html2_out report_dir
```

Produces an interactive report with boxplots and density plots per property
([example](http://mostlynerdless.de/files/report_readme/report.html)).

### Measure what the program itself reports

With `runner: output`, temci parses the benchmarked program's stdout as YAML
(`value: 42`) and treats those numbers as measurements — combine it with the
SEM target for "benchmark until your own metric is stable".

### Interactive setup without benchmarking

```sh
sudo temci short shell --preset usable   # a shell inside the benchmarking environment
temci init run_config                    # a commented template of all run_config options
temci init settings                      # a commented template of all settings
```

## Documentation

* Full docs: [temci.readthedocs.org](https://temci.readthedocs.org)
* Options reference: [`temci exec`](https://temci.readthedocs.io/en/latest/temci_exec.html),
  [`temci report`](https://temci.readthedocs.io/en/latest/temci_report.html)
* Issue tracker: [github.com/parttimenerd/temci/issues](https://github.com/parttimenerd/temci/issues)

## Contributing / testing

Bug reports and pull requests are welcome. The test suite is fast:

```sh
./test.sh                      # pytest incl. module doctests
TEMCI_TEST_CMD=1 ./test.sh     # same, invoking temci as subprocess
```

With uv: `uv run --python 3.12 --isolated --with-editable . --with pytest ./test.sh`.
CI runs both modes on Linux and macOS with Python 3.12 and the latest stable
Python.

## Auto completion

`temci completion bash` / `temci completion zsh` print the path of a generated
completion file. Add to your `.bashrc`/`.zshrc`:

```sh
. `temci_completion $0`
```

## Why the name?

Most good program names are taken. A good one should be unused on the relevant
platforms, short, pronounceable and loosely related to what the program does.
`temci` is lojban for *time*.

## License

GPLv3 (see [LICENSE](LICENSE)).
