"""G0.6: locks work. Two concurrent `check.py suite <x> --gpu` runs serialise (intervals recorded with time.monotonic, TM1); a benchmark (exclusive machine lock)
waits for a running suite, and a suite waits for a running benchmark. Pure file locks, no GPU needed. Everything runs in
a scratch clone with a scratch ORCHESTRA_LOCKDIR / ORCHESTRA_RESULTS (the real locks are never touched)."""
import subprocess
import sys
import time

import pytest

from p0lib import clone_env, write_probe

PROBE = '''
import os, time
def test_hold():
    log = os.environ["LOCKPROBE_LOG"]
    tag = os.environ["LOCKPROBE_TAG"]
    with open(log, "a") as f:
        f.write(f"{time.monotonic():.4f} start {tag}\\n")
    time.sleep(float(os.environ.get("LOCKPROBE_SLEEP", "2")))
    with open(log, "a") as f:
        f.write(f"{time.monotonic():.4f} end {tag}\\n")
'''
BENCH = ("import os,sys,time; log=sys.argv[1]; "
         "open(log,'a').write(f'{time.monotonic():.4f} start bench\\n'); time.sleep(float(sys.argv[2])); "
         "open(log,'a').write(f'{time.monotonic():.4f} end bench\\n')")


def events(log):
    out = {}
    for line in log.read_text().splitlines():
        t, kind, tag = line.split()
        out[(kind, tag)] = float(t)
    return out


def wait_for(log, kind, tag, timeout=60):
    t0 = time.monotonic()
    while time.monotonic() - t0 < timeout:
        if log.exists() and (kind, tag) in events(log):
            return
        time.sleep(0.05)
    raise AssertionError(f"timeout waiting for {kind} {tag}")


@pytest.fixture
def lockbed(make_clone, tmp_path):
    clone = make_clone()
    write_probe(clone, "lockprobe", PROBE)
    log = tmp_path / "probe.log"
    run_py = clone / "orchestra" / "bin" / "run"

    def suite(tag, sleep, *extra):
        env = clone_env(tmp_path, LOCKPROBE_LOG=log, LOCKPROBE_TAG=tag, LOCKPROBE_SLEEP=sleep)
        return subprocess.Popen([str(run_py), "python", "tests/check.py", "suite", "lockprobe", *extra], cwd=clone,
                                env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    def bench(sleep):
        env = clone_env(tmp_path)
        return subprocess.Popen([str(run_py), "python", "orchestra/bin/lock.py", "machine", "--exclusive", "--",
                                 sys.executable, "-c", BENCH, str(log), str(sleep)], cwd=clone, env=env,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    return suite, bench, log


def finish(*procs):
    outs = [p.communicate(timeout=180)[0] for p in procs]
    for p, o in zip(procs, outs):
        assert p.returncode == 0, o
    return outs


def test_gpu_suites_serialise_and_benchmark_waits_for_running_suites(lockbed):
    """A (gpu suite, running) ; B (gpu suite) and the benchmark are started while A runs."""
    suite, bench, log = lockbed
    a = suite("A", "2", "--gpu")
    wait_for(log, "start", "A")
    b = suite("B", "0.2", "--gpu")
    c = bench(0.2)
    out_a, out_b, out_c = finish(a, b, c)
    ev = events(log)
    assert ev[("end", "A")] <= ev[("start", "B")], f"two GPU suites overlapped: {ev}"
    assert "waiting for gpu lock" in out_b, out_b
    # the benchmark (exclusive machine lock) waits for both running suites, A and B
    assert ev[("start", "bench")] >= ev[("end", "A")] and ev[("start", "bench")] >= ev[("end", "B")], ev
    assert "waiting for machine lock" in out_c, out_c


def test_suites_wait_for_running_benchmark_and_plain_suites_share(lockbed):
    """The benchmark runs first; two plain suites are started during it: both wait, then run side by side."""
    suite, bench, log = lockbed
    c = bench(3.5)
    wait_for(log, "start", "bench")
    a = suite("A", "2")
    b = suite("B", "2")
    out_c, out_a, out_b = finish(c, a, b)
    ev = events(log)
    for tag, out in (("A", out_a), ("B", out_b)):
        assert ev[("start", tag)] >= ev[("end", "bench")], f"suite {tag} ran during the exclusive benchmark: {ev}"
        assert "waiting for machine lock" in out, out
    assert ev[("start", "A")] < ev[("end", "B")] and ev[("start", "B")] < ev[("end", "A")], \
        f"plain suites must share the machine lock (they were serialised): {ev}"
