"""G0.1a: check.py evidence rules (MERGE_SPEC v1.37 E1-E5; P2-AUDIT A6-1, A6-3, A9-1; tolerances.yaml P3a.G0.1a).

E1 a rejected fresh run is not evidence (the gates of that suite FAIL with the reason, no re-run loop);
E2 one run per suite per `gates` invocation; E3 incomplete runs (exitstatus not 0 / 1, no tests) are rejected, planted
records included; E4 every gate row stores evidence_file and exitstatus; E5 `check.py stub-failures` classes
stub / assert / code / other. Everything in a scratch clone with scratch results and locks, scratch suites only."""
import importlib.util
import json
import re


from p0lib import REPO, clone_env, run, write_probe

OK_PROBE = '''
def test_ok():
    pass
def test_other():
    pass
'''

TOUCH_PROBE = '''
import time
from pathlib import Path
def test_touch():
    # an untracked, non-ignored file written during the run: the tree fingerprint changes under the run (E1)
    Path("untracked_during_run.txt").write_text(repr(time.time()))
'''

GATES_TWO = ("PX:\n  GX.1:\n    kind: P\n    suite: {s}\n    gpu: false\n    tests: all\n"
             "  GX.2:\n    kind: P\n    suite: {s}\n    gpu: false\n    tests:\n"
             "      - tests/contract/{s}/test_{s}.py::test_{t}\n")


def check(clone, env, *args):
    return run([clone / "orchestra" / "bin" / "run", "python", "tests/check.py", *args], clone, env=env)


def bed(make_clone, tmp_path, suite, probe, test_name, gates_yaml=None):
    clone = make_clone()
    write_probe(clone, suite, probe)
    (clone / "orchestra" / "contracts" / "gates.yaml").write_text(
        gates_yaml or GATES_TWO.format(s=suite, t=test_name))
    env = clone_env(tmp_path)
    p = check(clone, env, "freeze-ids", suite)
    assert p.returncode == 0, p.stdout + p.stderr
    return clone, env


def results(tmp_path, suite):
    return sorted((tmp_path / "results" / suite).glob("*.json"))


def gate_rows(tmp_path, phase="PX"):
    gj = json.loads(next((tmp_path / "results").glob(f"gates-{phase}-*.json")).read_text())
    return {r["gate"]: r for r in gj["gates"]}


# ---------------------------------------------------------------- E1, E2, E4

def test_e1_rejected_fresh_run_is_not_evidence_and_is_not_rerun(make_clone, tmp_path):
    """A test touches an untracked file during the run: the fresh run's tree fingerprint changed, so it is rejected,
    both gates of the suite FAIL with the reason printed, and exactly one run was made (no re-run loop)."""
    clone, env = bed(make_clone, tmp_path, "touchprobe", TOUCH_PROBE, "touch")
    p = check(clone, env, "gates", "PX")
    out = p.stdout + p.stderr
    assert p.returncode == 1, out
    assert "tree fingerprint differs (or the tree changed during the run)" in out, out
    rows = gate_rows(tmp_path)
    assert {r["result"] for r in rows.values()} == {"FAIL"}, rows
    for r in rows.values():
        assert "tree fingerprint differs" in r.get("rejected", ""), r
    (rec_file,) = results(tmp_path, "touchprobe")                       # E2: one run, both gates judged on it
    rec = json.loads(rec_file.read_text())
    assert rec["tree_fp"] != rec["tree_fp_end"]
    assert rec["exitstatus"] == 0 and len(rec["tests"]) == 1             # the run itself was complete and green


def test_e2_e4_one_run_per_suite_and_rows_name_the_evidence(make_clone, tmp_path):
    """Two gates (`tests: all` and a prefix) on one scratch suite without evidence: exactly one new results file, both
    gates judged on it, both rows carry evidence_file and exitstatus (printed and stored); a second invocation takes
    the stored record (no new file) and names the same file."""
    clone, env = bed(make_clone, tmp_path, "okprobe", OK_PROBE, "ok")
    p = check(clone, env, "gates", "PX")
    out = p.stdout + p.stderr
    assert p.returncode == 0, out
    (rec_file,) = results(tmp_path, "okprobe")
    rows = gate_rows(tmp_path)
    assert {r["result"] for r in rows.values()} == {"PASS"}, rows
    for gid, r in rows.items():
        assert r["evidence_file"].endswith(rec_file.name), (gid, r)
        assert r["exitstatus"] == 0, (gid, r)
    assert out.count(rec_file.name) >= 2, out                              # printed per row
    assert "exitstatus 0" in out, out
    p2 = check(clone, env, "gates", "PX")
    assert p2.returncode == 0, p2.stdout + p2.stderr
    assert results(tmp_path, "okprobe") == [rec_file]
    assert all(r["evidence_file"].endswith(rec_file.name) for r in gate_rows(tmp_path).values())


# ---------------------------------------------------------------- E3

def load_check_module():
    spec = importlib.util.spec_from_file_location("p3t2_check_mod", REPO / "tests" / "check.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def good_record():
    return {"commit": "c0", "branch": "b0", "kexpr": None, "dataset": "peru", "pytest_env": {}, "pytest_cmd": [],
            "data_env": {}, "tree_fp": "fp", "tree_fp_end": "fp", "config_sha256": {"x": "1"},
            "derived_manifest_sha256": "d", "golden_manifest_sha256": "g", "exitstatus": 0,
            # A7-1 (OV1): the provenance fields a record written by this check.py carries (clean, or equal to this
            # process's own overrides when the suite itself runs in scratch mode); P4-T3 frozen-test change
            "orchestra_env": load_check_module().orchestra_env(),
            "self_checks": {"fork_origin": str(REPO / "src" / "parcels" / "__init__.py"), "fork_from_checkout": True,
                            "lockdir": "L", "lockdir_default": True, "prefix": "P", "prefix_default": True},
            "tests": [{"nodeid": "tests/contract/s/test_s.py::test_a", "outcome": "passed", "duration": 0.1}]}


def reject(mod, rec):
    return mod.reject_reason(rec, "c0", "b0", "fp", {"x": "1"}, {"derived_manifest_sha256": "d", "golden_manifest_sha256": "g"})


def test_e3_reject_reason_rejects_incomplete_runs():
    mod = load_check_module()
    assert reject(mod, good_record()) is None
    assert reject(mod, {**good_record(), "exitstatus": 1}) is None            # tests failed: complete, usable evidence
    for status in (-9, -15, 2, 3, 4, 5):
        why = reject(mod, {**good_record(), "exitstatus": status})
        assert why and "incomplete run" in why and f"exitstatus {status}" in why, (status, why)
    for status in (0, 1):
        why = reject(mod, {**good_record(), "exitstatus": status, "tests": []})
        assert why and "incomplete run" in why and "0 tests" in why, (status, why)
    why = reject(mod, {**good_record(), "exitstatus": -9, "tests": []})        # the planted audit case (A6-3)
    assert why == "incomplete run (exitstatus -9, 0 tests)", why
    why = reject(mod, {**good_record(), "exitstatus": 2, "tests": good_record()["tests"] * 10})
    assert why == "incomplete run (exitstatus 2, 10 tests)", why
    assert reject(mod, {k: v for k, v in good_record().items() if k != "exitstatus"})   # no exitstatus at all


def test_e3_planted_incomplete_records_never_stick_and_gates_rerun(make_clone, tmp_path):
    """A killed record {"exitstatus": -9, "tests": []} and an interrupted one (exitstatus 2, 10 tests), both planted
    newer than a good run of the same tree: `gates` ignores them (it does not report FAIL 'missing all' without a
    run) and judges the older complete record, or re-runs when there is none."""
    clone, env = bed(make_clone, tmp_path, "okprobe", OK_PROBE, "ok")
    p = check(clone, env, "suite", "okprobe")
    assert p.returncode == 0, p.stdout + p.stderr
    (good,) = results(tmp_path, "okprobe")
    rec = json.loads(good.read_text())
    stamp = rec["time_utc"]
    killed = dict(rec, exitstatus=-9, tests=[], time_utc="9" + stamp[1:])
    interrupted = dict(rec, exitstatus=2, tests=rec["tests"] * 5, time_utc="9" + stamp[1:])
    (good.parent / f"{'9' + stamp[1:]}-killed.json").write_text(json.dumps(killed))
    (good.parent / f"{'9' + stamp[1:]}-zinterrupted.json").write_text(json.dumps(interrupted))
    before = results(tmp_path, "okprobe")
    assert len(before) == 3
    p = check(clone, env, "gates", "PX")
    assert p.returncode == 0, p.stdout + p.stderr
    assert results(tmp_path, "okprobe") == before, "the older complete record was usable: no re-run expected"
    assert {r["gate"]: r["evidence_file"] for r in gate_rows(tmp_path).values()} \
        == {"GX.1": str(good), "GX.2": str(good)}
    # with only the incomplete records left, gates must run the suite itself and PASS on the fresh run
    good.unlink()
    p = check(clone, env, "gates", "PX")
    assert p.returncode == 0, p.stdout + p.stderr
    after = results(tmp_path, "okprobe")
    assert len(after) == 3, [f.name for f in after]
    fresh = [f for f in after if f not in before]
    assert len(fresh) == 1
    assert {r["evidence_file"] for r in gate_rows(tmp_path).values()} == {str(fresh[0])}
    assert {r["exitstatus"] for r in gate_rows(tmp_path).values()} == {0}


# ---------------------------------------------------------------- E5

IFACE = "def fn():\n    raise NotImplementedError('scratch stub')\n"
IMPL = "def fn():\n    raise ValueError('scratch behaviour defect')\n"

STUB_HEAD = '''
import ast
import pytest  # noqa
import sys
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src" / "parcels" / "scratchp"))
import interfaces
import _impl


def test_stub():
    interfaces.fn()

def test_assert():
    assert 1 == 2, "planted false assert"

def test_code():
    _impl.fn()

def test_fail_call():
    pytest.fail("planted")

def test_did_not_raise():
    with pytest.raises(ValueError):
        pass

def test_passes_on_stub():
    assert True
'''
OTHER_TEST = '''

def test_other():
    for _ in ast.walk(None):                  # a defect in the test itself (D-063)
        pass
'''
COLLECTION_ERROR = '''
import ast
for _ in ast.walk(None):
    pass

def test_never_collected():
    pass
'''


def stub_bed(make_clone, tmp_path, suite, body):
    clone = make_clone()
    d = clone / "src" / "parcels" / "scratchp"
    d.mkdir(parents=True, exist_ok=True)
    (d / "interfaces.py").write_text(IFACE)
    (d / "_impl.py").write_text(IMPL)
    write_probe(clone, suite, body)
    return clone, clone_env(tmp_path)


def classes_of(out):
    got = {}
    for m in re.finditer(r"^\[stub-failures\] (stub|assert|code|other)\s+(\S+)", out, re.M):
        got[m.group(2).split("::")[-1]] = m.group(1)
    return got


def test_e5_stub_failures_classes_and_exit_status(make_clone, tmp_path):
    clone, env = stub_bed(make_clone, tmp_path, "stubprobe", STUB_HEAD + OTHER_TEST)
    p = check(clone, env, "stub-failures", "stubprobe")
    out = p.stdout + p.stderr
    assert p.returncode != 0, out                                   # a class "other" refuses the freeze
    assert classes_of(out) == {"test_stub": "stub", "test_assert": "assert", "test_code": "code",
                               "test_fail_call": "assert", "test_did_not_raise": "assert", "test_other": "other"}, out
    assert "test_passes_on_stub" in out and "PASSED ON STUBS" in out
    (rec_file,) = results(tmp_path, "stubprobe")
    rec = json.loads(rec_file.read_text())
    extra = {k.split("::")[-1]: v for k, v in rec["extra"].items()}
    assert extra["test_stub"]["failure_class"] == "stub" and extra["test_stub"]["exc_type"] == "NotImplementedError"
    assert extra["test_stub"]["crash_path"] == "src/parcels/scratchp/interfaces.py"
    assert extra["test_code"]["failure_class"] == "code" and extra["test_code"]["exc_type"] == "ValueError"
    assert extra["test_code"]["crash_path"] == "src/parcels/scratchp/_impl.py"
    assert extra["test_assert"]["failure_class"] == "assert" and extra["test_assert"]["exc_type"] == "AssertionError"
    assert extra["test_did_not_raise"]["exc_type"] == "Failed"
    assert extra["test_other"]["failure_class"] == "other" and extra["test_other"]["exc_type"] in ("TypeError", "AttributeError")
    assert extra["test_other"]["crash_path"].startswith("tests/contract/stubprobe/")
    assert all("failure_class" not in v for k, v in extra.items() if k == "test_passes_on_stub")


def test_e5_exit_zero_without_other_and_collection_error_is_other(make_clone, tmp_path):
    """Classes stub / assert / code alone give exit status 0 (the counts are printed); a collection error is class
    other (non-zero)."""
    clone, env = stub_bed(make_clone, tmp_path, "stubprobe", STUB_HEAD)
    p = check(clone, env, "stub-failures", "stubprobe")
    out = p.stdout + p.stderr
    assert p.returncode == 0, out
    assert classes_of(out) == {"test_stub": "stub", "test_assert": "assert", "test_code": "code",
                               "test_fail_call": "assert", "test_did_not_raise": "assert"}, out
    assert re.search(r"stub 1, assert 3, code 1, other 0", out), out
    write_probe(clone, "colprobe", COLLECTION_ERROR)
    p = check(clone, env, "stub-failures", "colprobe")
    out = p.stdout + p.stderr
    assert p.returncode != 0, out
    assert "other" in out and "FREEZE REFUSED" in out, out
