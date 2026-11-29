"""G0.6b (P4a): peak_rss_tree_mb in the results JSON (MERGE_SPEC v1.56 A9-2 (host); tolerances.yaml P4a.G0.6b rss_tree).
The largest sum of VmRSS over the pytest process and its live descendants, sampled from /proc every 0.5 s, MB of 1e6 B.
A scratch suite whose test starts two children of 300 MB each at once records peak_rss_tree_mb >= 600 while
peak_rss_mb (the largest single process, MP4) stays below 450. Scratch clone, scratch locks and results."""
import json
import subprocess
import sys
import time

from p0lib import clone_env, run, write_probe

PROBE = '''
import subprocess, sys, time

CHILD = ("import sys, time\\n"
         "b = bytearray(b'\\\\x01') * 300_000_000\\n"      # 300 MB, every page touched
         "print('ready', flush=True)\\n"
         "time.sleep(float(sys.argv[1]))\\n")


def test_two_children_at_once():
    kids = [subprocess.Popen([sys.executable, "-c", CHILD, "3"], stdout=subprocess.PIPE, text=True) for _ in range(2)]
    for k in kids:
        assert k.stdout.readline().strip() == "ready"
    time.sleep(2.0)                     # both alive and resident together for >= 2 s (sampler interval 0.5 s)
    for k in kids:
        k.wait(timeout=30)
        assert k.returncode == 0
'''
TRIVIAL = "def test_ok():\n    pass\n"


def check(clone, env, *args):
    return run([clone / "orchestra" / "bin" / "run", "python", "tests/check.py", *args], clone, env=env)


def record(tmp_path, suite):
    (f,) = (tmp_path / "results" / suite).glob("*.json")
    return json.loads(f.read_text())


def test_tree_peak_sums_concurrent_children_while_the_single_process_peak_does_not(make_clone, tmp_path):
    clone = make_clone()
    write_probe(clone, "rsstree", PROBE)
    write_probe(clone, "rsstrivial", TRIVIAL)
    env = clone_env(tmp_path)
    p = check(clone, env, "suite", "rsstree")
    assert p.returncode == 0, p.stdout + p.stderr
    r = record(tmp_path, "rsstree")
    assert r["peak_rss_tree_mb"] >= 600, r.get("peak_rss_tree_mb")
    assert 250 <= r["peak_rss_mb"] < 450, r["peak_rss_mb"]                # MP4's field: unchanged, single process
    assert r["peak_rss_tree_mb"] > r["peak_rss_mb"]
    assert "not heavy but peaked" not in p.stdout                          # reported only: no new WARNING
    p = check(clone, env, "suite", "rsstrivial")
    assert p.returncode == 0, p.stdout + p.stderr
    t = record(tmp_path, "rsstrivial")
    assert isinstance(t["peak_rss_tree_mb"], (int, float)) and 0 < t["peak_rss_tree_mb"] < 450, t["peak_rss_tree_mb"]
    assert t["peak_rss_mb"] > 0 and t["heavy"] is False                    # MP4 fields still there
