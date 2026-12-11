# temci

[![build and test](https://github.com/parttimenerd/temci/actions/workflows/test.yml/badge.svg)](https://github.com/parttimenerd/temci/actions/workflows/test.yml)
[![PyPI version](https://badge.fury.io/py/temci.svg)](https://badge.fury.io/py/temci)
[![docs](https://readthedocs.org/projects/temci/badge/?version=latest&style=flat)](https://temci.readthedocs.org)

An advanced benchmarking tool written in Python 3. temci runs programs many
times, keeps the environment stable while doing so (CPU pinning via cpusets,
tuning via Linux plugins), tells you *statistically* whether two measurements
differ, and produces nice reports (console, HTML5, CSV, VelCom, CodeSpeed).

*temci* is [lojban](https://en.wikipedia.org/wiki/Lojban) for *time*.

## Install

Requires **Python >= 3.12** (CI gates on 3.12 and the latest stable Python).

```sh
pip install temci   # or: uv tool install temci, or uvx temci ...
```

Note: PyPI may serve a newer version than the latest git tag; for the exact
current state install from the repository:

```sh
pip install https://github.com/parttimenerd/temci/archive/master.tar.gz
```

Development setup (used by this repo's CI and by `test.sh`):

```sh
uv run --python 3.13 --isolated --with-editable . --with pytest ./test.sh
```

### Platform support

* **Linux**: Full support, including cpuset-based CPU pinning and all
  environment plugins (`/proc` and `/sys` based, most need root)
* **macOS**: Benchmarking, reporting and parallel runs work. cpuset pinning and
  Linux-only plugins degrade with a warning. Install GNU time via
  `brew install gnu-time`
* **Windows**: Not supported

## Quick start

Benchmark two commands against each other, three runs each:

```sh
$ temci short exec "sleep 0.01" "sleep 0.02" --runs 3 --discarded_runs 0
Benchmark 3 times
Benchmark 1 out of 3
Benchmark 2 out of 3
Benchmark 3 out of 3
Report for single runs
sleep 0.01           (    3 single benchmarks)
	 etime mean =         10.000m, deviation =    0.00000%

sleep 0.02           (    3 single benchmarks)
	 etime mean =         20.000m, deviation =    0.00000%

Unequal program blocks
	 sleep 0.01  ⟷   sleep 0.02
		 etime confidence =  100%, speed up =   -100.00%
```

This wrote a `run_output.yaml` file that contains all measurements:

```sh
$ temci report run_output.yaml --properties etime
Report for single runs
sleep 0.01           (    3 single benchmarks)
	 etime mean =         10.000m, deviation =    0.00000%

sleep 0.02           (    3 single benchmarks)
	 etime mean =         20.000m, deviation =    0.00000%

Unequal program blocks
	 sleep 0.01  ⟷   sleep 0.02
		 etime confidence =  100%, speed up =   -100.00%
```

`--reporter html2` produces an interactive HTML report with boxplots and
density plots (see [report.html demo](http://mostlynerdless.de/files/report_readme/report.html)).

## Benchmark files

For more than trivial cases, describe the program blocks in a YAML file:

```yaml
# input.exec.yaml
- attributes:
    description: awk sum
  run_config:
    run_cmd: awk 'BEGIN{s=0;for(i=0;i<200000;i++)s+=i;print s}'
- attributes:
    description: sed first line
  run_config:
    run_cmd: sed -n 1p demo.c
    min_runs: 20
```

```sh
temci exec input.exec.yaml --runs 3 --discarded_runs 0
```

Each block can configure its own commands, environment variables, working
directory, revision (git), output validation, run count bounds and
runner-specific options. See
[temci exec](https://temci.readthedocs.io/en/latest/temci_exec.html)
for the whole file format.

## Benchmark until accurate enough

`--min_runs`/`--max_runs` bound the number of runs, but temci can also stop
when the *estimate* is good enough (new in 0.8.0): set a target for the
standard error of the mean (SEM) either globally or per block:

```sh
temci exec input.exec.yaml --target_standard_error 0.5 --target_property etime
```

or per block in the benchmark file:

```yaml
- attributes:
    description: my program
  run_config:
    run_cmd: ./my_program
    runner: output       # program prints "value: <number>" as YAML
    target_property: value
    target_standard_error: 3
```

```sh
$ temci exec sem.yaml --min_runs 2 --max_runs 10 --discarded_runs 0
Benchmark 2 to 10 times
Benchmark 1 out of 2 to 10
Benchmark 2 out of 2 to 10
Benchmark 3 out of 2 to 10
Benchmark 4 out of 2 to 10
```

Run 4 stopped the benchmarking: the SEM of the measured values
`[0, 10, 0, 10]` is `2.89 <= 3`. A fixed `runs` count always takes
precedence, and `min_runs`/`max_runs` bounds are always respected.

## Getting a stable environment

Benchmark measurements lie when the system changes between runs. With root
privileges temci pins processes to cores via cpusets and can disable
interference sources (`/proc`, `/sys` based, **Linux only**):

```sh
sudo temci short exec "my_program" --preset usable --runs 20
```

Available environment plugins (individually toggleable, all documented in
[the plugins section](https://temci.readthedocs.io/en/latest/temci_exec.html#plugins)):

* `cpuset` — pin benchmarked programs to dedicated cores (with
  `--cpuset_parallel` for parallel benchmarking)
* `nice`, `other_nice` — scheduling priorities
* `cpu_governor`, `disable_turbo_boost`, `disable_intel_turbo`, `disable_amd_boost` — frequency control
* `disable_ht` — disable hyper-threading
* `disable_aslr` — disable address space layout randomization
* `disable_swap`, `drop_fs_caches`, `flush_cpu_caches`, `sync` — cache/IO control
* `preheat`, `sleep` — warm-up and quiescence

On macOS these are detected and skipped with a warning; benchmarking and
reporting (and cpuset-less parallel runs) work there anyway.

## Measuring more than time

The default runner is GNU time. Other runners:

* `perf_stat`, `perf_events` — hardware counters via `perf` (Linux)
* `rusage` — `getrusage(2)` measurements (context switches, page faults, …)
* `spec`, `spec.py` — SPEC CPU benchmark harness integration
* `output` — parse the program's own stdout as YAML (`value: 42`) and store it
  as measurements (works with `parse_output` too)

## Reports

Reporters: `console`, `html2` (interactive HTML with boxplots/density plots),
`csv`, `codespeed`, `codespeed2` and `velcom` (continuous benchmarking and
CI-friendly comparisons). temci pairs benchmark blocks with each other, runs a
statistical tester (t-test or KS/Anderson-Darling per `stats/tester`) and
reports *unequal* blocks with confidence and speed-up values — ideal for CI
regression checks. Use `--append` and `temci build` (see
[temci build](https://temci.readthedocs.io/en/latest/temci_build.html)) to
integrate builds and to re-run only failed blocks.

## Shell environment setup only

`temci short shell` gives you an interactive shell inside the benchmarking
environment without benchmarking anything:

```sh
sudo temci short shell --preset usable
```

## Auto completion

`temci completion bash` / `temci completion zsh` print the path of a generated
completion file. Add to your `.bashrc`/`.zshrc`:

```sh
. `temci_completion $0`
```

## Documentation

* Full docs: [temci.readthedocs.org](https://temci.readthedocs.org)
* Issue tracker: [github.com/parttimenerd/temci/issues](https://github.com/parttimenerd/temci/issues)

## Contributing / testing

Bug reports and pull requests are welcome. The test suite is fast and does not
need a JVM or dump files for most cases:

```sh
./test.sh                      # pytest incl. module doctests
TEMCI_TEST_CMD=1 ./test.sh     # same, invoking temci as subprocess
```

CI runs both modes on Linux and macOS with Python 3.12 and the latest stable Python.

## License

GPLv3 (see [LICENSE](LICENSE)).
