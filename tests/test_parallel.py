"""Regression tests for parallel benchmarking (issue #94)."""
import copy
from queue import Queue

from tests.utils import run_temci_proc
from temci.run.run_driver import RunProgramBlock
from temci.run.run_worker_pool import ParallelRunWorkerPool
from temci.utils.settings import Settings


def test_parallel_submission_without_deadline_issue_94():
    pool = ParallelRunWorkerPool.__new__(ParallelRunWorkerPool)
    pool.end_time = -1
    pool.submit_queue = Queue()
    block = RunProgramBlock(0, {"cmd": "true"}, {})

    assert pool.submit(block, 0, 1) is True
    assert pool.submit_queue.get_nowait() == (block, 0, 1)


def test_parallel_workers_have_independent_drivers_issue_94():
    prior = copy.deepcopy(Settings().prefs)
    pool = None
    try:
        Settings().set("run/cpuset/parallel", 2)
        pool = ParallelRunWorkerPool()
        assert len(pool.threads) == 2
        assert pool.threads[0].driver is not pool.threads[1].driver
    finally:
        if pool is not None:
            pool.teardown()
        Settings().load_from_dict(prior)


def test_parallel_exec_issue_94():
    result = run_temci_proc(
        "short exec true 'echo true' --runs 2 --discarded_runs 0 --cpuset_parallel 2",
        timeout=30,
    )
    runs = [run for run in result.yaml_contents["run_output.yaml"] if "attributes" in run]
    assert len(runs) == 2, repr(result.out + result.err)
    assert all(len(run["data"]["stime"]) == 2 for run in runs)
    assert "Make the True discarded benchmarks" not in result.out
    assert "Traceback" not in result.out + result.err


def test_parallel_exec_with_failing_command_issue_94():
    # a failing block in parallel mode must be recorded, not crash the worker pool
    result = run_temci_proc(
        "short exec true 'false' --runs 1 --discarded_runs 0 --cpuset_parallel 2",
        expect_success=False, timeout=30,
    )
    combined = result.out + result.err
    assert "Traceback" not in combined
    assert "Unexpected return code 1" in combined
