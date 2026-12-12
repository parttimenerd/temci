"""Platform and cpuset regression tests that do not require root privileges."""
import logging

import tests.utils  # noqa: F401 - initialize temci's settings and registries
import temci.run.cpuset as cpuset_module
from temci.run.cpuset import CPUSet, CONTROLLER_SUB_BENCH_SET


def test_single_core_cpuset_is_returned_as_a_list(monkeypatch):
    cpu_set = CPUSet.__new__(CPUSet)
    monkeypatch.setattr(cpu_set, "_has_set", lambda name: True)
    monkeypatch.setattr(cpu_set, "_relname", lambda name: name)
    monkeypatch.setattr(cpu_set, "_cset", lambda argument: "0\n1\n2\ncpus 3\n")

    assert cpu_set._cpus_of_set("") == [3]


def test_automatic_parallel_layout_leaves_a_base_core(monkeypatch):
    monkeypatch.setattr(cpuset_module, "has_root_privileges", lambda: True)
    monkeypatch.setattr(cpuset_module, "on_apple_os", lambda: False)
    monkeypatch.setattr(CPUSet, "_cpus_of_set", lambda self, name: list(range(8)))
    monkeypatch.setattr(CPUSet, "_init_cpuset", lambda self: None)

    cpu_set = CPUSet(active=True, parallel=-1, base_core_number=1,
                     sub_core_number=1, temci_in_base_set=True)

    assert cpu_set.parallel_number == 7
    assert cpu_set.base_core_number == 1


def test_delete_set_uses_its_argument(monkeypatch):
    cpu_set = CPUSet.__new__(CPUSet)
    calls = []
    monkeypatch.setattr(cpu_set, "_cset", calls.append)

    cpu_set._delete_set("temci.set.0")

    assert len(calls) == 1
    assert "temci.set.0" in calls[0]


def test_parallel_controller_gets_a_distinct_core(monkeypatch):
    cpu_set = CPUSet.__new__(CPUSet)
    cpu_set.active = True
    cpu_set.parallel = 2
    cpu_set.parallel_number = 2
    cpu_set.base_core_number = 3
    cpu_set.av_cores = 8
    cpu_set.sub_core_number = 1
    cpu_set.temci_in_base_set = False
    created = []
    monkeypatch.setattr(cpuset_module.os.path, "exists", lambda path: True)
    monkeypatch.setattr(cpu_set, "_get_av_cpus", lambda: list(range(8)))
    monkeypatch.setattr(cpu_set, "_create_cpuset", lambda name, cpus: created.append((name, cpus)))
    monkeypatch.setattr(cpu_set, "_move_all_to_new_root", lambda: None)
    monkeypatch.setattr(cpu_set, "_move_process_to_set", lambda name: None)

    cpu_set._init_cpuset()

    controller = next(cpus for name, cpus in created if name == CONTROLLER_SUB_BENCH_SET)
    assert controller == [3]


def test_cpuset_degrades_cleanly_on_macos(monkeypatch, caplog):
    monkeypatch.setattr(cpuset_module, "on_apple_os", lambda: True)
    monkeypatch.setattr(cpuset_module, "has_root_privileges", lambda: True)
    monkeypatch.setattr(CPUSet, "_cpus_of_set", lambda self, name: (_ for _ in ()).throw(
        AssertionError("macOS must not inspect Linux cpusets")))
    caplog.set_level(logging.WARNING)

    cpu_set = CPUSet(active=True, parallel=2)

    assert not cpu_set.active
    assert cpu_set.parallel_number == 2
    assert any("not supported on macOS" in record.message for record in caplog.records)


# --- teardown paths (residual item: cpuset teardown was only smoke-tested) ---

def _fake_cpu_set(monkeypatch, own_sets, delete):
    cpu_set = CPUSet.__new__(CPUSet)
    cpu_set.active = True
    cpu_set.own_sets = own_sets
    monkeypatch.setattr(cpu_set, "_delete_set", delete)
    return cpu_set


def test_teardown_inactive_does_nothing(monkeypatch):
    cpu_set = CPUSet.__new__(CPUSet)
    cpu_set.active = False
    monkeypatch.setattr(cpu_set, "_delete_set", lambda s: (_ for _ in ()).throw(AssertionError))
    cpu_set.teardown()  # must not raise


def test_teardown_deletes_every_own_set(monkeypatch):
    deleted = []
    cpu_set = _fake_cpu_set(monkeypatch, ["temci.set.0", "temci.set.1", "temci.controller", "newroot"],
                            deleted.append)
    cpu_set.teardown()
    assert deleted == ["temci.set.0", "temci.set.1", "temci.controller", "newroot"]


def test_teardown_tolerates_never_created_sets(monkeypatch):
    """Partial set creation (init died midway) is the normal teardown input:
    deleting a nonexistent set raises EnvironmentError from cset and must be skipped."""
    deleted = []
    def delete(name):
        deleted.append(name)
        if name.endswith(".2"):
            raise EnvironmentError("no such set")
    cpu_set = _fake_cpu_set(monkeypatch, ["temci.set.0", "temci.set.1", "temci.set.2"], delete)
    cpu_set.teardown()
    assert deleted == ["temci.set.0", "temci.set.1", "temci.set.2"]


def test_teardown_deletes_remaining_sets_before_reraising(monkeypatch):
    """A non-EnvironmentError (or a Ctrl-C as KeyboardInterrupt, a BaseException) on one
    set must not leave the other sets stale; the first error is still raised."""
    deleted = []
    def delete(name):
        deleted.append(name)
        if name == "a":
            raise KeyboardInterrupt()
        if name == "b":
            raise RuntimeError("unexpected")
    cpu_set = _fake_cpu_set(monkeypatch, ["a", "b", "c"], delete)
    raised = None
    try:
        cpu_set.teardown()
    except BaseException as ex:
        raised = ex
    assert deleted == ["a", "b", "c"]
    assert isinstance(raised, KeyboardInterrupt)


def test_init_failure_forces_teardown(monkeypatch):
    """If _init_cpuset dies part-way (e.g. signal), the already-planned sets must be torn down."""
    monkeypatch.setattr(cpuset_module, "has_root_privileges", lambda: True)
    monkeypatch.setattr(cpuset_module, "on_apple_os", lambda: False)
    monkeypatch.setattr(CPUSet, "_cpus_of_set", lambda self, name: list(range(8)))
    deleted = []
    monkeypatch.setattr(CPUSet, "_delete_set", lambda self, name: deleted.append(name))
    def broken_init(self):
        raise KeyboardInterrupt()
    monkeypatch.setattr(CPUSet, "_init_cpuset", broken_init)

    raised = None
    try:
        CPUSet(active=True, parallel=2, base_core_number=1, sub_core_number=1, temci_in_base_set=True)
    except BaseException as ex:
        raised = ex
    assert isinstance(raised, KeyboardInterrupt)
    assert len(deleted) == 5  # 2 sub sets + controller + new root + old bench set


def test_move_process_failure_forces_teardown(monkeypatch):
    deleted = []
    cpu_set = _fake_cpu_set(monkeypatch, ["temci.set.0", "temci.controller"], deleted.append)
    cpu_set.parallel_number = 1
    monkeypatch.setattr(cpu_set, "_move_process_to_set", lambda name, pid: (_ for _ in ()).throw(
        EnvironmentError("cpuset busy")))

    raised = None
    try:
        cpu_set.move_process_to_set(42, 0)
    except BaseException as ex:
        raised = ex
    assert isinstance(raised, EnvironmentError)  # must still escape after the forced teardown
    assert deleted == ["temci.set.0", "temci.controller"]
