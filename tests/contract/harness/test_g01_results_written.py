"""G0.1 (results part): `check.py suite` writes a results JSON and an attempts.jsonl entry; the attempt budget stops
repeated identical failures (exit 3); evidence hygiene (D-009): the results JSON records -k and ORCHESTRA_P0_DATASET,
and `check.py gates` ignores -k and non-default-dataset results and re-runs the suite. All in a scratch clone with a
scratch ORCHESTRA_RESULTS (the real results directory is never touched)."""
import json
from pathlib import Path

from p0lib import clone_env, run, write_probe

PROBE = '''
import os
import pytest
def test_ok():
    pass
def test_other():
    pass
@pytest.mark.skipif(not os.environ.get("PROBE_FAIL"), reason="probe skip reason text")
def test_maybe():
    pass
def test_fail():
    assert os.environ.get("PROBE_FAIL") != "1"
'''


def check(clone, env, *args):
    return run([clone / "orchestra" / "bin" / "run", "python", "tests/check.py", *args], clone, env=env)


def results(tmp_path, suite="resprobe"):
    return sorted((tmp_path / "results" / suite).glob("*.json"))


def test_results_json_attempts_and_evidence_fields(make_clone, tmp_path):
    clone = make_clone()
    write_probe(clone, "resprobe", PROBE)
    env = clone_env(tmp_path, ORCHESTRA_P0_DATASET="piece")
    p = check(clone, env, "suite", "resprobe", "--task", "T-RES", "--budget", "5", "-k", "ok or other or maybe")
    assert p.returncode == 0, p.stdout + p.stderr
    (r,) = results(tmp_path)
    data = json.loads(r.read_text())
    for key in ("suite", "commit", "branch", "dirty", "gpu", "elapsed_s", "lock_wait_s", "time_utc", "exitstatus",
                "tests", "kexpr", "dataset_env", "dataset"):
        assert key in data, key
    # evidence hygiene: -k and the dataset are recorded
    assert data["kexpr"] == "ok or other or maybe"
    assert data["dataset_env"] == "piece" and data["dataset"] == "piece"
    outcomes = {t["nodeid"].split("::")[-1]: t["outcome"] for t in data["tests"]}
    assert outcomes == {"test_ok": "passed", "test_other": "passed", "test_maybe": "skipped"}
    assert data["lock_wait_s"] >= 0 and data["elapsed_s"] > 0
    (a,) = [json.loads(x) for x in (tmp_path / "results" / "attempts.jsonl").read_text().splitlines()]
    assert a["task"] == "T-RES" and a["suite"] == "resprobe" and a["passed"] is True and a["signature"] is None
    # the skip reason reaches the results JSON through the sidecar
    skips = [v for k, v in data["extra"].items() if k.endswith("test_maybe")]
    assert skips and skips[0]["skip_reason"] == "probe skip reason text", data.get("extra")
    assert not list((tmp_path / "results" / "resprobe").glob("*.extra"))


def test_attempt_budget_exhaustion(make_clone, tmp_path):
    clone = make_clone()
    write_probe(clone, "failprobe", "def test_fail():\n    assert False\n")
    env = clone_env(tmp_path)
    rcs = [check(clone, env, "suite", "failprobe", "--task", "T-BUD", "--budget", "2") for _ in range(2)]
    assert [p.returncode for p in rcs] == [1, 3], [p.stdout[-300:] for p in rcs]
    assert "ATTEMPT BUDGET EXHAUSTED" in rcs[1].stdout
    recs = [json.loads(x) for x in (tmp_path / "results" / "attempts.jsonl").read_text().splitlines()]
    assert len({r["signature"] for r in recs}) == 1 and all(not r["passed"] for r in recs)
    assert recs[0]["failing"] == ["tests/contract/failprobe/test_failprobe.py::test_fail"]


def test_gates_use_only_valid_evidence(make_clone, tmp_path):
    """gates ignore -k and non-default-dataset results and re-run; a skipped test is not a pass; a prefix that matches
    no collected test is 'missing'."""
    clone = make_clone()
    write_probe(clone, "resprobe", PROBE)
    (clone / "orchestra" / "contracts" / "gates.yaml").write_text(
        "PX:\n  GX.1:\n    kind: P\n    suite: resprobe\n    gpu: false\n    tests:\n"
        "      - tests/contract/resprobe/test_resprobe.py::test_ok\n"
        "      - tests/contract/resprobe/test_resprobe.py::test_other\n"
        "PY:\n  GY.1:\n    kind: P\n    suite: resprobe\n    gpu: false\n    tests:\n"
        "      - tests/contract/resprobe/test_resprobe.py::test_maybe\n"
        "  GY.2:\n    kind: P\n    suite: resprobe\n    gpu: false\n    tests:\n"
        "      - tests/contract/resprobe/test_nonexistent.py\n")
    env = clone_env(tmp_path)
    # 1. a -k run and a piece run exist (both newest): gates must not use them, it re-runs the suite
    check(clone, env, "suite", "resprobe", "-k", "test_ok")
    check(clone, dict(env, ORCHESTRA_P0_DATASET="piece"), "suite", "resprobe", "-k", "not fail")
    assert len(results(tmp_path)) == 2
    g = check(clone, dict(env, ORCHESTRA_P0_DATASET="piece"), "gates", "PX")
    assert g.returncode == 0 and "GX.1" in g.stdout and "PASS" in g.stdout, g.stdout + g.stderr
    files = results(tmp_path)
    assert len(files) == 3, [f.name for f in files]
    fresh = [d for d in (json.loads(f.read_text()) for f in files) if not d["kexpr"] and d["dataset"] == "peru"]
    assert len(fresh) == 1 and fresh[0]["dataset_env"] is None, "gates must re-run without -k and without a dataset"
    # 2. the valid default run is used (no new file), also when a newer -k run exists
    check(clone, env, "suite", "resprobe", "-k", "test_ok")
    assert len(results(tmp_path)) == 4
    g = check(clone, env, "gates", "PY")
    assert len(results(tmp_path)) == 4, "gates must reuse the valid run, not re-run"
    assert g.returncode == 1, g.stdout
    gj = json.loads(next((tmp_path / "results").glob("gates-PY-*.json")).read_text())
    rows = {r["gate"]: r for r in gj["gates"]}
    assert rows["GY.1"]["result"] == "FAIL" and rows["GY.1"]["failing"], "a skipped test must not count as passed"
    assert rows["GY.2"]["result"] == "FAIL" and rows["GY.2"]["missing"]
