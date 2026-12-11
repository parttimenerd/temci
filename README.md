# temci

[![build and test](https://github.com/parttimenerd/temci/actions/workflows/test.yml/badge.svg)](https://github.com/parttimenerd/temci/actions/workflows/test.yml)
[![PyPI version](https://badge.fury.io/py/temci.svg)](https://badge.fury.io/py/temci)
[![docs](https://readthedocs.org/projects/temci/badge/?version=latest&style=flat)](https://temci.readthedocs.org)

**temci is a statistical benchmarking runner for the command line that executes programs repeatedly in a controlled environment, isolates CPUs via Linux cpusets, and produces hypothesis-tested reports for humans and CI.**

*temci* is [Lojban](https://en.wikipedia.org/wiki/Lojban) for *time*.

Instead of guessing from a single `time` invocation whether a code change is actually slower, ask temci to run both versions in randomized order and test the difference:

```sh
$ temci short exec \
    -d "sha256" "python3 -c 'import hashlib; hashlib.sha256(b\"x\" * 80_000_000).hexdigest()'" \
    -d "sha512" "python3 -c 'import hashlib; hashlib.sha512(b\"x\" * 80_000_000).hexdigest()'" \
    --runs 10
$ temci report --properties "etime|utime|max_res_set"
Report for single runs
sha256               (   10 single benchmarks)
	 etime       mean =     6(7).(000)m, deviation =   11.65709%
	 max_res_set mean =       95.32480k, deviation =    0.09781%
	 utime       mean =       40.00000m, deviation =    0.00000%

sha512               (   10 single benchmarks)
	 etime       mean =     8(9).(000)m, deviation =    9.33329%
	 max_res_set mean =       95.36480k, deviation =    0.08974%
	 utime       mean =       60.00000m, deviation =    0.00000%

Equal program blocks
	 sha256  ⟷   sha512
		 max_res_set confidence =   36%, speed up =     -0.04%

Unequal program blocks
	 sha256  ⟷   sha512
		 etime       confidence =  100%, speed up =    -32.84%
		 utime       confidence =  100%, speed up =    -50.00%
```

Memory footprint (`max_res_set`) is statistically indistinguishable; elapsed wall time (`etime`) and user CPU time (`utime`) regressed by `32.84%` and `50.00%` at `100%` confidence.

---

## 30 seconds to your first measurement

Benchmark any two shell commands directly without writing a config file:

```sh
$ temci short exec \
    -d "json.dumps"   "python3 -c 'import json; json.dumps(list(range(1_000_000)))'" \
    -d "pickle.dumps" "python3 -c 'import pickle; pickle.dumps(list(range(1_000_000)))'" \
    --runs 10
Make the 1 discarded benchmarks
Discarded benchmark 1 out of 1
Benchmark 1 out of 10
... # [trimmed: Benchmarks 2..9]
Benchmark 10 out of 10
Report for single runs
json.dumps           (   10 single benchmarks)
	 avg_mem_usage mean =           0.000, deviation =         0.0
	 avg_res_set   mean =           0.000, deviation =         0.0
	 etime         mean =     (71).(000)m, deviation =    4.22535%
	 max_res_set   mean =       63.44960k, deviation =    0.15096%
	 stime         mean =       10.00000m, deviation =    0.00000%
	 utime         mean =         50.000m, deviation =    0.00000%

pickle.dumps         (   10 single benchmarks)
	 avg_mem_usage mean =           0.000, deviation =         0.0
	 avg_res_set   mean =           0.000, deviation =         0.0
	 etime         mean =     5(5).(000)m, deviation =   27.27273%
	 max_res_set   mean =       60.70720k, deviation =    0.16451%
	 stime         mean =     1(1).(000)m, deviation =   27.27273%
	 utime         mean =     3(1).(000)m, deviation =    9.67742%
```

Every run writes `run_output.yaml` with the raw observations. Run `temci report` (which defaults to `run_output.yaml`) to evaluate the pairwise hypothesis tests:

```sh
$ temci report --properties "etime|utime|max_res_set"
... # [trimmed: Report for single runs]
Unequal program blocks
	 json.dumps  ⟷   pickle.dumps
		 etime       confidence =   99%, speed up =     22.54%
		 max_res_set confidence =  100%, speed up =      4.32%
		 utime       confidence =  100%, speed up =     38.00%
```

### What is behind those numbers?

* **SI units and significant-digit parentheses**: `m` is milli ($10^{-3}$), `k` is kilo ($10^{3}$), `M` is mega ($10^{6}$). Digits in parentheses lie within the order of magnitude of $2\sigma$: `5(5).(000)m` means a mean of `55 ms` where the ones digit already fluctuates across runs.
* **`deviation`**: standard deviation relative to the mean ($\sigma / \mu$).
* **`Equal` / `Unequal` / `Uncertain`**: temci runs a hypothesis test (`t`-test by default; `--tester ks` or `anderson` available) against `stats.uncertainty_range` (`0.05`–`0.15` by default). Pairs with $p < 0.05$ land in **Unequal**, $p > 0.15$ in **Equal**, and anything in between in **Uncertain** (needs more runs).
* **`speed up`**: for a pair `A ⟷ B`, computed as $(\text{mean}(A) - \text{mean}(B)) / \text{mean}(A)$. A positive value (`+22.54%`) means `B` is faster/smaller than `A`; a negative value (`-32.84%`) means `B` is slower/larger than `A` (a regression when `A` is your baseline).
* **Measured properties**: `etime` (wall-clock elapsed time), `utime`/`stime` (user/kernel CPU time), `max_res_set` (peak RSS), `avg_mem_usage`/`avg_res_set`, and `__ov-time` (measurement overhead, hidden in reports by default).

---

## A real benchmark: adaptive SEM stopping, timeouts, and custom metrics

For repeatable benchmarks, declare your program blocks in a YAML file (`bench.yaml`). Here we compare `gzip -6` (default) against `gzip -1` (fast) on a 42 MB JSONL log file (`logs.jsonl`), using three features together:

1. **`target_standard_error`** + **`target_property`**: instead of picking an arbitrary fixed run count, tell temci to stop each block as soon as the standard error of the mean ($\text{SEM} = s / \sqrt{n}$) of `etime` drops to `0.002` seconds (`2 ms`), bounded by `min_runs: 4` and `max_runs: 15`.
2. **Per-block `max_block_time`**: cap each individual execution at `"5s"` so a hung command fails cleanly instead of stalling a CI job.
3. **`parse_output: true`**: parse `key: value` YAML lines from the benchmarked command's stdout (`compressed_bytes`) alongside the `time` runner's wall time, CPU time, and RSS.

First, generate the 42 MB test payload and write `bench.yaml`:

```sh
python3 -c 'open("logs.jsonl", "w").writelines(f"{{\"id\": {i}, \"user\": \"user_{i%997}\", \"event\": \"click\", \"latency_ms\": {(i*37)%500}}}\n" for i in range(600_000))'

cat > bench.yaml <<'EOF'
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
EOF
```

Run the benchmark with `temci run`:

```sh
$ temci run bench.yaml
Make the 1 discarded benchmarks
Discarded benchmark 1 out of 1
Benchmark 1 out of 4 to 15
Benchmark 2 out of 4 to 15
Benchmark 3 out of 4 to 15
Benchmark 4 out of 4 to 15
Benchmark 5 out of 4 to 15
Benchmark 6 out of 4 to 15
Benchmark 7 out of 4 to 15
Report for single runs
gzip -6 (default)    (    7 single benchmarks)
	 avg_mem_usage    mean =           0.000, deviation =         0.0
	 avg_res_set      mean =           0.000, deviation =         0.0
	 compressed_bytes mean =          4.535M, deviation =    0.00000%
	 etime            mean =    1(62).(857)m, deviation =    2.77393%
	 max_res_set      mean =        2.37943k, deviation =    0.30377%
	 stime            mean =      (7).(143)m, deviation =   63.24555%
	 utime            mean =        140.000m, deviation =    0.00000%

gzip -1 (fast)       (    4 single benchmarks)
	 avg_mem_usage    mean =           0.000, deviation =         0.0
	 avg_res_set      mean =           0.000, deviation =         0.0
	 compressed_bytes mean =          5.278M, deviation =    0.00000%
	 etime            mean =         80.000m, deviation =    0.00000%
	 max_res_set      mean =        2.38400k, deviation =    0.47457%
	 stime            mean =      (2).(500)m, deviation =  173.20508%
	 utime            mean =         70.000m, deviation =    0.00000%
```

Notice the adaptive sample sizes:
* `gzip -1 (fast)` had zero `etime` jitter at `80.000m`, so its SEM was `0 <= 0.002` right after `min_runs: 4` — temci stopped running it after **4 single benchmarks**.
* `gzip -6 (default)` had `2.77%` deviation (`1(62).(857)m`), so temci continued running only that block until round **7**, when $s / \sqrt{7}$ dropped below `2 ms`, then stopped well before `max_runs: 15`.

Now inspect the comparison report:

```sh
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
```

The trade-off is quantified in one view: `gzip -1` cuts wall time by **50.88%** (`162.9 ms` → `80.0 ms`), keeps RSS unchanged (`Equal`), and increases compressed output size by **16.38%** (`4.535 MB` → `5.278 MB`, shown as `-16.38%` because lower is better).

---

## Why temci feels good in practice

### Discarded warm-up runs and randomized execution
By default, temci runs **1 discarded warm-up iteration** per block (`--discarded_runs 1`) before recording data and **shuffles block execution order** (`--shuffle`) in every round so cold caches and background drift do not bias one candidate.

### Linux cpuset isolation and system tuning
On Linux with root privileges, `--preset usable` activates environment-stabilizing plugins (`cpuset`, `cpu_governor`, `disable_swap`, `sync`, `nice`, `disable_aslr`, `disable_ht`, `disable_turbo_boost`) — moving the rest of the OS onto a base cpuset and pinning the benchmark to dedicated cores, then restoring the system on teardown:

```sh
sudo temci short exec "./my_binary --bench" --runs 20 --preset usable
```

On multi-core machines, benchmark blocks in parallel across isolated core sets with `--cpuset_parallel N` (or `-1` to size automatically across available cores):

```sh
$ temci short exec -d "gzip -1" "gzip -1 -c logs.jsonl > /dev/null" \
    -d "gzip -6" "gzip -6 -c logs.jsonl > /dev/null" \
    --runs 10 --cpuset_parallel 2
```

### Machine-readable outputs for CI and trend tracking
Every `run_output.yaml` can be exported to CSV, [VelCom](https://github.com/IPDSnelting/velcom) JSON, CodeSpeed, or interactive HTML5 without re-running the benchmark:

```sh
$ temci report --reporter csv --properties "etime|utime|max_res_set|compressed_bytes"
description,compressed_bytes[mean],etime[mean],max_res_set[mean],utime[mean]
gzip -6 (default),4534597.000,0.16286,2379.429,0.140
gzip -1 (fast),5277564.000,0.080,2384.000,0.070

$ temci report --reporter velcom --properties "etime|compressed_bytes" --velcom_out ci-results.json
```

Drop it into a GitHub Actions workflow to gate PRs (temci exits `0` on success, `1` if a benchmarked command fails or times out, `255` on configuration errors) and archive results:

```yaml
- name: Run benchmarks and export CI metrics
  run: |
    temci run bench.yaml
    temci report --properties "etime|utime|max_res_set"
    temci report --reporter velcom --velcom_out ci-results.json
```

### Interactive HTML5 reports
Generate a standalone HTML report with boxplots, histograms, and pairwise comparison tables:

```sh
temci report run_output.yaml --reporter html2 --html2_out report_dir
```

### Custom runners and interactive environment shells
* **`runner: output`**: when a benchmark harness already times itself, set `runner: output` in `run_config` (or `--runner output`) and emit YAML (`throughput: 1420.5`) on stdout.
* **`runner: perf_stat`** (Linux): sample hardware performance counters via `perf stat` (`--runner perf_stat`).
* **Templates and environment shell**:
  ```sh
  temci init run_config                    # generate a commented input.exec.yaml template
  temci init settings                      # generate a commented settings.yaml template
  sudo temci short shell --preset usable   # open an interactive shell inside the tuned environment
  ```

---

## Install

Requires **Python >= 3.12**.

```sh
uv tool install "temci @ git+https://github.com/parttimenerd/temci"
# or with pip:
pip install "temci @ git+https://github.com/parttimenerd/temci"
```

> **PyPI version note:** PyPI currently serves `0.8.5` from before the December 2026 revival. Until the `0.8.6` release is uploaded to PyPI, install directly from git as shown above to get Python 3.12+ support, per-block `max_block_time`, `target_standard_error`, and parallel runner fixes. Once `0.8.6` is live on PyPI, use `uv tool install "temci>=0.8.6"` or `pip install "temci>=0.8.6"`.

### Platform requirements

* **Linux**: full support, including `cpuset` core isolation, `perf_stat`, and `/proc` + `/sys` tuning plugins (most tuning plugins require root). Requires GNU `time` (`apt install time`).
* **macOS**: full support for benchmarking, parallel workers, and reporting; Linux-only plugins (`cpuset`, `cpu_governor`, etc.) degrade cleanly with a warning. Install GNU time via Homebrew (`brew install gnu-time`).
* **Windows**: unsupported.

### Shell completion

```sh
. `temci_completion bash`   # or: . `temci_completion zsh`
```

---

## Documentation, contributing, and license

* **Documentation**: [temci.readthedocs.org](https://temci.readthedocs.org) ([`temci exec`](https://temci.readthedocs.io/en/latest/temci_exec.html), [`temci report`](https://temci.readthedocs.io/en/latest/temci_report.html)) and [`doc/`](doc/) in this repository.
* **Contributing**: bug reports and pull requests are welcome at [github.com/parttimenerd/temci/issues](https://github.com/parttimenerd/temci/issues). Run the test suite via `uv run --python 3.12 --isolated --with-editable . --with pytest ./test.sh` (set `TEMCI_TEST_CMD=1` for subprocess CLI tests).
* **License**: GPLv3 — see [LICENSE](LICENSE).
