"""G0.6b (P4a): ORCHESTRA_GPU_LOCK in the pytest child's environment (MERGE_SPEC v1.53 CX4; tolerances.yaml P4a.G0.6b
gpu_lock_env). check.py sets ORCHESTRA_GPU_LOCK=held iff it holds the gpu lock (`suite <x> --gpu`, and `gates` for a
gpu: true gate); otherwise the variable is not in the child's environment, even if check.py's own environment has it.
A scratch suite whose conftest copies the GPU suites' collection check fails at collection naming ORCHESTRA_GPU_LOCK
without --gpu and passes with it. Scratch clone, scratch lock directory and results, file locks only, no GPU hardware."""
import fcntl
import json
import os
from pathlib import Path

import pytest

from p0lib import clone_env, run, write_probe

PROBE = '''
import fcntl, json, os


def test_record_env():
    value = os.environ.get("ORCHESTRA_GPU_LOCK")
    blocked = False
    with open(os.path.join(os.environ["ORCHESTRA_LOCKDIR"], "gpu.lock"), "a+") as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            fcntl.flock(f, fcntl.LOCK_UN)
        except BlockingIOError:
            blocked = True
    with open(os.environ["ENVPROBE_OUT"], "a") as out:
        out.write(json.dumps({"value": value, "gpu_lock_blocked": blocked}) + "\\n")
'''
# the collection check of a GPU suite's conftest (MERGE_SPEC v1.53 CX4): fail, never skip
CONFTEST = '''
import os

if os.environ.get("ORCHESTRA_GPU_LOCK") != "held":
    raise RuntimeError("ORCHESTRA_GPU_LOCK is not set to 'held': run this suite through check.py suite <name> --gpu")
'''
GATES = ("PG:\n  GG.1:\n    kind: P\n    suite: gpuenv\n    gpu: true\n    tests:\n"
         "      - tests/contract/gpuenv/test_gpuenv.py\n"
         "PN:\n  GN.1:\n    kind: P\n    suite: envprobe\n    gpu: false\n    tests:\n"
         "      - tests/contract/envprobe/test_envprobe.py\n")


@pytest.fixture
def bed(make_clone, tmp_path):
    clone = make_clone()
    write_probe(clone, "envprobe", PROBE)
    write_probe(clone, "gpuenv", PROBE)
    (clone / "tests" / "contract" / "gpuenv" / "conftest.py").write_text(CONFTEST)
    (clone / "orchestra" / "contracts" / "gates.yaml").write_text(GATES)
    out = tmp_path / "envprobe.jsonl"

    def check(*args, **extra):
        env = clone_env(tmp_path, ENVPROBE_OUT=out, **extra)
        return run([clone / "orchestra" / "bin" / "run", "python", "tests/check.py", *args], clone, env=env)

    def seen():
        return [json.loads(x) for x in out.read_text().splitlines()] if out.exists() else []
    return clone, check, seen, tmp_path


def test_child_environment_has_the_variable_only_under_gpu(bed):
    """`suite --gpu`: the child sees ORCHESTRA_GPU_LOCK=held while the gpu lock is held (it cannot take it itself).
    Without --gpu: the variable is absent and the lock is free, also when check.py's own environment has the variable."""
    clone, check, seen, tmp_path = bed
    p = check("suite", "envprobe", "--gpu")
    assert p.returncode == 0, p.stdout + p.stderr
    assert seen() == [{"value": "held", "gpu_lock_blocked": True}], seen()
    p = check("suite", "envprobe")
    assert p.returncode == 0, p.stdout + p.stderr
    assert seen()[1:] == [{"value": None, "gpu_lock_blocked": False}], seen()
    p = check("suite", "envprobe", ORCHESTRA_GPU_LOCK="held")            # an inherited value must not leak
    assert p.returncode == 0, p.stdout + p.stderr
    assert seen()[2:] == [{"value": None, "gpu_lock_blocked": False}], seen()


def test_gpu_suite_conftest_fails_at_collection_without_the_variable_and_passes_with_it(bed):
    """The scratch conftest fails the session at collection (not a skip) naming ORCHESTRA_GPU_LOCK when check.py runs
    the suite without --gpu, even if check.py's own environment carries the variable; with --gpu the suite passes."""
    clone, check, seen, tmp_path = bed
    for extra in ({}, {"ORCHESTRA_GPU_LOCK": "held"}):
        p = check("suite", "gpuenv", **extra)
        assert p.returncode != 0, p.stdout + p.stderr
        assert "ORCHESTRA_GPU_LOCK" in p.stdout + p.stderr, p.stdout + p.stderr
        assert seen() == [], "no test may have run"
    p = check("suite", "gpuenv", "--gpu")
    assert p.returncode == 0, p.stdout + p.stderr
    assert seen() == [{"value": "held", "gpu_lock_blocked": True}]
    (rf,) = [f for f in (tmp_path / "results" / "gpuenv").glob("*.json") if json.loads(f.read_text())["tests"]]
    rec = json.loads(rf.read_text())
    assert rec["gpu"] is True and [t["outcome"] for t in rec["tests"]] == ["passed"]


def test_gates_run_a_gpu_true_gate_under_the_gpu_lock_and_a_gpu_false_gate_without(bed):
    """`gates` for a gpu: true gate runs its suite with ORCHESTRA_GPU_LOCK=held (the scratch conftest would otherwise
    fail at collection); for a gpu: false gate the variable is absent."""
    clone, check, seen, tmp_path = bed
    run([clone / "orchestra" / "bin" / "run", "python", "tests/check.py", "freeze-ids", "gpuenv", "envprobe"], clone,
        env=clone_env(tmp_path, ENVPROBE_OUT=tmp_path / "unused.jsonl"), check=True)
    g = check("gates", "PG")
    assert g.returncode == 0, g.stdout + g.stderr
    assert seen() == [{"value": "held", "gpu_lock_blocked": True}], seen()
    g = check("gates", "PN")
    assert g.returncode == 0, g.stdout + g.stderr
    assert seen()[1:] == [{"value": None, "gpu_lock_blocked": False}], seen()


def test_stub_failures_runs_a_gpu_true_suite_under_the_gpu_lock_and_a_gpu_false_suite_without(bed):
    """`stub-failures <suite>` (P4-T4d): a suite named by a gpu: true gate runs with ORCHESTRA_GPU_LOCK=held (the scratch conftest
    would otherwise fail at collection, class other, FREEZE REFUSED); a gpu: false suite runs without the variable."""
    clone, check, seen, tmp_path = bed
    p = check("stub-failures", "gpuenv")
    assert p.returncode == 0, p.stdout + p.stderr
    assert seen() == [{"value": "held", "gpu_lock_blocked": True}], seen()
    p = check("stub-failures", "envprobe")
    assert p.returncode == 0, p.stdout + p.stderr
    assert seen()[1:] == [{"value": None, "gpu_lock_blocked": False}], seen()
