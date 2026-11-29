"""G0.6a: memory policy of tests/check.py (MERGE_SPEC v1.37 MP1-MP4, MP6; tolerances.yaml P3a.G0.6a heavy_lock).

A suite is heavy iff gates.yaml's `suites` table lists it with `heavy: true` (MP1); a heavy run holds the machine lock
exclusive (MP2), plain runs share it (G0.6 unchanged); every results JSON records `peak_rss_mb` and `heavy` (MP4);
`gates` runs suites one after the other, each heavy one exclusive (MP6); no test file of a heavy suite starts check.py
(MP3, static). Scratch suites and a scratch `suites` table in a scratch clone with scratch locks and results; the real
locks are never touched. Overlap is judged on recorded time.monotonic intervals (system-wide on Linux; TM1, D-098 (2))."""
import ast
import json
import subprocess
import time
from pathlib import Path

import pytest
import yaml

from p0lib import REPO, clone_env, write_probe

CONTRACT = REPO / "orchestra" / "contracts" / "gates.yaml"
TESTS_ROOT = REPO / "tests" / "contract"
SUBPROCESS_FUNCS = {"run", "call", "Popen", "check_call", "check_output", "system", "popen"}

PROBE = '''
import os, time
def test_hold():
    log = os.environ["LOCKPROBE_LOG"]
    with open(log, "a") as f:
        f.write(f"{time.monotonic():.4f} start @TAG@\\n")
    time.sleep(float(os.environ.get("LOCKPROBE_SLEEP", "1")))
    with open(log, "a") as f:
        f.write(f"{time.monotonic():.4f} end @TAG@\\n")
'''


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


def disjoint(ev, a, b):
    return ev[("end", a)] <= ev[("start", b)] or ev[("end", b)] <= ev[("start", a)]


@pytest.fixture
def bed(make_clone, tmp_path):
    """Scratch clone with scratch suites hv1..hv3 (heavy), pl1 (listed, not heavy), un1 / un2 (not listed), and a
    scratch `suites` table in the clone's gates.yaml (plus the gate group PX: gates GX.1 on hv1 and GX.2 on hv2)."""
    clone = make_clone()
    for name in ("hv1", "hv2", "hv3", "pl1", "un1", "un2"):
        write_probe(clone, name, PROBE.replace("@TAG@", name))
    table = {"suites": {"hv1": {"heavy": True}, "hv2": {"heavy": True}, "hv3": {"heavy": True},
                        "pl1": {"heavy": False}},
             "PX": {"GX.1": {"kind": "P", "suite": "hv1", "gpu": False, "tests": ["tests/contract/hv1/test_hv1.py"]},
                    "GX.2": {"kind": "P", "suite": "hv2", "gpu": False, "tests": ["tests/contract/hv2/test_hv2.py"]}}}
    (clone / "orchestra" / "contracts" / "gates.yaml").write_text(yaml.safe_dump(table))
    log = tmp_path / "probe.log"
    run_py = clone / "orchestra" / "bin" / "run"

    def check(*args, sleep="1"):
        env = clone_env(tmp_path, LOCKPROBE_LOG=log, LOCKPROBE_SLEEP=sleep)
        return subprocess.Popen([str(run_py), "python", "tests/check.py", *args], cwd=clone, env=env,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    return clone, check, log, tmp_path


def finish(*procs):
    outs = [p.communicate(timeout=180)[0] for p in procs]
    for p, o in zip(procs, outs):
        assert p.returncode in (0, 1), o                    # `gates` here may FAIL (no frozen ids): only the run matters
    return outs


def result_json(tmp_path, suite):
    files = sorted((tmp_path / "results" / suite).glob("*.json"))
    return files, [json.loads(f.read_text()) for f in files]


def test_heavy_runs_never_overlap_anything_and_gates_run_suites_one_after_the_other(bed):
    """MP1, MP2, MP6. A plain run is in progress; a `gates` invocation over two heavy suites and a third heavy
    `suite` run are started meanwhile. Every run that involves a heavy suite is disjoint in time from every other
    run, the plain run included; the gates run its suites one after the other and each exactly once (E2)."""
    clone, check, log, tmp_path = bed
    pl = check("suite", "pl1", sleep="3")
    wait_for(log, "start", "pl1")
    g = check("gates", "PX", sleep="0.8")
    h = check("suite", "hv3", sleep="0.8")
    out_pl, out_g, out_h = finish(pl, g, h)
    ev = events(log)
    tags = ["pl1", "hv1", "hv2", "hv3"]
    for i, a in enumerate(tags):
        for b in tags[i + 1:]:
            assert disjoint(ev, a, b), f"{a} and {b} overlapped although a heavy suite is involved: {ev}"
    assert ev[("end", "pl1")] <= min(ev[("start", t)] for t in ("hv1", "hv2", "hv3")), \
        f"a heavy run started while a plain run was in progress: {ev}"
    assert "waiting for machine lock" in out_h, out_h               # the heavy run waited for the plain run
    for name in ("hv1", "hv2"):
        files, _ = result_json(tmp_path, name)
        assert len(files) == 1, f"gates ran {name} {len(files)} times"
    assert ev[("end", "hv1")] <= ev[("start", "hv2")], f"gates ran its suites side by side: {ev}"


def test_plain_and_unlisted_suites_still_share_and_results_record_peak_rss_and_heavy(bed):
    """MP1 (a suite not listed is not heavy, with a WARNING), MP2 (plain runs overlap: G0.6 unchanged), MP4."""
    clone, check, log, tmp_path = bed
    a = check("suite", "pl1", sleep="2")
    b = check("suite", "un1", sleep="2")
    c = check("suite", "un2", sleep="2")
    out_a, out_b, out_c = finish(a, b, c)
    ev = events(log)
    for x, y in (("pl1", "un1"), ("pl1", "un2"), ("un1", "un2")):
        assert ev[("start", x)] < ev[("end", y)] and ev[("start", y)] < ev[("end", x)], \
            f"plain / unlisted suites {x}, {y} did not share the machine lock: {ev}"
    assert "WARNING" in out_b and "un1" in out_b and "not listed" in out_b, out_b      # MP1: unlisted directory
    assert "WARNING" in out_c and "un2" in out_c, out_c
    for name, heavy in (("pl1", False), ("un1", False), ("un2", False)):
        _, recs = result_json(tmp_path, name)
        (r,) = recs
        assert r["heavy"] is heavy, (name, r.get("heavy"))
        assert isinstance(r["peak_rss_mb"], (int, float)) and r["peak_rss_mb"] > 0, (name, r.get("peak_rss_mb"))
        assert r["peak_rss_mb"] < 1500                                # a tiny probe: far below the plain-suite warning
    assert "not heavy but peaked" not in out_a


def test_heavy_result_records_heavy_peak_and_static_policy_checks(bed, tmp_path_factory):
    """MP4 for a heavy suite: `heavy` is true, peak_rss_mb > 0, the lock wait is still recorded. Then the static MP1 / MP3
    checks (kept in this test so that none of them can pass on a check.py that does not know heavy suites)."""
    clone, check, log, tmp_path = bed
    (out,) = finish(check("suite", "hv1", sleep="0.1"))
    _, (r,) = result_json(tmp_path, "hv1")
    assert r["heavy"] is True
    assert r["peak_rss_mb"] > 0
    assert r["lock_wait_s"] >= 0
    assert "tests/contract/hv1 is not listed" not in out, out        # hv1 is listed
    static_real_table_lists_every_suite_with_contracted_flags()
    static_real_heavy_suites_never_start_check_py()
    static_planted_file_is_reported(tmp_path_factory.mktemp("mp3"))


# ---------------------------------------------------------------- MP3: static check over the heavy suites

def check_py_in_subprocess_calls(path: Path) -> list[int]:
    """Line numbers of calls to subprocess-like functions (run, call, Popen, check_call, check_output, system, popen)
    that mention `check.py` in a string anywhere in their arguments."""
    tree = ast.parse(path.read_text(), filename=str(path))
    hits = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        f = node.func
        name = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", None)
        if name not in SUBPROCESS_FUNCS:
            continue
        if any(isinstance(c, ast.Constant) and isinstance(c.value, str) and "check.py" in c.value
               for arg in [*node.args, *(k.value for k in node.keywords)] for c in ast.walk(arg)):
            hits.append(node.lineno)
    return sorted(hits)


def mp3_violations(root: Path, suites: dict) -> dict[str, list[int]]:
    out = {}
    for name, ent in suites.items():
        if isinstance(ent, dict) and ent.get("heavy") is True:
            for f in sorted((root / name).rglob("test_*.py")) if (root / name).is_dir() else []:
                lines = check_py_in_subprocess_calls(f)
                if lines:
                    out[str(f.relative_to(root))] = lines
    return out


def static_real_heavy_suites_never_start_check_py():
    """MP3 over the real tests/contract and the real `suites` table (every suite listed heavy)."""
    suites = yaml.safe_load(CONTRACT.read_text())["suites"]
    heavy = sorted(n for n, e in suites.items() if e.get("heavy") is True)
    assert heavy, "gates.yaml lists no heavy suite"
    assert mp3_violations(TESTS_ROOT, suites) == {}


def static_planted_file_is_reported(tmp_path):
    """The static check itself: planted subprocess calls naming check.py in a heavy suite are reported; a mention
    in a docstring or a comment, and the same call in a plain suite (harness), are not."""
    (tmp_path / "hv").mkdir()
    (tmp_path / "plain").mkdir()
    (tmp_path / "hv" / "test_bad1.py").write_text(
        "import subprocess, sys\n\ndef test_x():\n    subprocess.run([sys.executable, 'tests/check.py', 'suite', 'a'])\n")
    (tmp_path / "hv" / "test_bad2.py").write_text(
        "from p0lib import run\n\ndef test_x(tmp_path):\n    run(['orchestra/bin/run', 'python', str(tmp_path / 'check.py')], tmp_path)\n")
    (tmp_path / "hv" / "test_good.py").write_text(
        '"""runs nothing like check.py gates"""\n\n# check.py is only mentioned here\ndef test_x():\n    s = "check.py"\n')
    (tmp_path / "plain" / "test_nested.py").write_text(
        "import subprocess\n\ndef test_x():\n    subprocess.run(['python', 'tests/check.py'])\n")
    found = mp3_violations(tmp_path, {"hv": {"heavy": True}, "plain": {"heavy": False}})
    assert sorted(found) == ["hv/test_bad1.py", "hv/test_bad2.py"], found


def static_real_table_lists_every_suite_with_contracted_flags():
    """MP1: every suite directory is listed; harness and the plain suites are not heavy (G0.1 / G0.6 nest check.py
    runs: MP3), kelpstep and the Phase 3 suites runloop and output are, and, since D-097 (P4-T0), data, conversion and wfield."""
    suites = yaml.safe_load(CONTRACT.read_text())["suites"]
    dirs = {p.name for p in TESTS_ROOT.iterdir()
            if p.is_dir() and p.name not in ("expected_ids", "__pycache__") and any(p.glob("test_*.py"))}
    assert dirs <= set(suites), f"suite directories missing from gates.yaml `suites`: {sorted(dirs - set(suites))}"
    for name in ("harness", "mesh"):                         # MP1 "Not heavy" (P4-T3: was also data, conversion, wfield)
        assert suites[name]["heavy"] is False, name
    for name in ("kelpstep", "runloop", "output", "data", "conversion", "wfield"):    # D-097: data, conversion, wfield
        assert suites[name]["heavy"] is True, name
