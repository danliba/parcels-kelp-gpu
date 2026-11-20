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


def freeze(clone, env):
    """Freeze the expected node ids of the probe suite (not asserted: the old check.py has no such subcommand)."""
    return check(clone, env, "freeze-ids", "resprobe")


GATES_OK = ("PX:\n  GX.1:\n    kind: P\n    suite: resprobe\n    gpu: false\n    tests:\n"
            "      - tests/contract/resprobe/test_resprobe.py::test_ok\n"
            "      - tests/contract/resprobe/test_resprobe.py::test_other\n")
GATES_FILE = ("PF:\n  GF.1:\n    kind: P\n    suite: resprobe\n    gpu: false\n    tests:\n"
              "      - tests/contract/resprobe/test_resprobe.py\n")


def setup(make_clone, tmp_path, gates_yaml=GATES_OK, **extra):
    clone = make_clone()
    write_probe(clone, "resprobe", PROBE)
    (clone / "orchestra" / "contracts" / "gates.yaml").write_text(gates_yaml)
    env = clone_env(tmp_path, **extra)
    freeze(clone, env)
    return clone, env


def gate_rows(tmp_path, phase):
    gj = json.loads(next((tmp_path / "results").glob(f"gates-{phase}-*.json")).read_text())
    return {r["gate"]: r for r in gj["gates"]}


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
    env = clone_env(tmp_path)
    freeze(clone, env)
    (clone / "orchestra" / "contracts" / "gates.yaml").write_text(
        "PX:\n  GX.1:\n    kind: P\n    suite: resprobe\n    gpu: false\n    tests:\n"
        "      - tests/contract/resprobe/test_resprobe.py::test_ok\n"
        "      - tests/contract/resprobe/test_resprobe.py::test_other\n"
        "PY:\n  GY.1:\n    kind: P\n    suite: resprobe\n    gpu: false\n    tests:\n"
        "      - tests/contract/resprobe/test_resprobe.py::test_maybe\n"
        "  GY.2:\n    kind: P\n    suite: resprobe\n    gpu: false\n    tests:\n"
        "      - tests/contract/resprobe/test_nonexistent.py\n")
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


# ----------------------------------------------------------------------------------------------------------------
# P1-T0 evidence rules (audit I4-1..I4-4, I3-1). A rejected run is shown by `gates` re-running the suite (one more
# results file), an accepted one by `gates` re-using it (no new file).

def test_full_default_run_is_evidence_and_fields_recorded(make_clone, tmp_path):
    """Rules 1-6: a full run on default data is reused by `gates`, and records every new field."""
    clone, env = setup(make_clone, tmp_path)
    assert check(clone, env, "suite", "resprobe").returncode == 0
    (r,) = results(tmp_path)
    d = json.loads(r.read_text())
    assert d["pytest_env"].get("PYTEST_ADDOPTS") in (None, "")
    assert set(d["data_env"]) == {"ORCHESTRA_DERIVED", "ORCHESTRA_RAW", "ORCHESTRA_GOLDEN", "ORCHESTRA_P0_DATASET",
                                  "ORCHESTRA_RESULTS"}
    assert all(d["data_env"][k] is None for k in ("ORCHESTRA_DERIVED", "ORCHESTRA_RAW", "ORCHESTRA_GOLDEN",
                                                   "ORCHESTRA_P0_DATASET"))
    assert d["data_env"]["ORCHESTRA_RESULTS"] == str(tmp_path / "results")
    for k in ("derived_manifest_sha256", "golden_manifest_sha256"):
        assert k in d and (d[k] is None or len(d[k]) == 64), k
    assert len(d["tree_fp"]) == 64 and d["tree_fp_end"] == d["tree_fp"]
    assert set(d["config_sha256"]) == {"tests/conftest.py", "tests/contract/conftest.py", "pyproject.toml"}
    assert d["config_sha256"]["pyproject.toml"] and d["config_sha256"]["tests/contract/conftest.py"]
    g = check(clone, env, "gates", "PX")
    assert g.returncode == 0, g.stdout + g.stderr
    assert len(results(tmp_path)) == 1, "a full default run is evidence: gates must reuse it"


def test_selection_runs_are_not_evidence(make_clone, tmp_path):
    """Rule 1: -k and PYTEST_ADDOPTS (--deselect, -x, -m ...) runs are recorded but never evidence; the re-run made by
    `gates` drops PYTEST_ADDOPTS."""
    clone, env = setup(make_clone, tmp_path)
    ids = "tests/contract/resprobe/test_resprobe.py::test_other"
    for addopts in (f"--deselect {ids}", "-x", "-m nosuchmark", "--lf", "--sw", "-k test_ok"):
        for old in results(tmp_path):
            old.unlink()                       # only the selection run exists, so reuse would be visible
        assert check(clone, dict(env, PYTEST_ADDOPTS=addopts), "suite", "resprobe").returncode in (0, 1, 5)
        newest = json.loads(results(tmp_path)[-1].read_text())
        assert newest["pytest_env"]["PYTEST_ADDOPTS"] == addopts, "PYTEST_ADDOPTS must be recorded"
        g = check(clone, dict(env, PYTEST_ADDOPTS=addopts), "gates", "PX")
        assert len(results(tmp_path)) == 2, f"{addopts!r}: gates must re-run, not reuse the selection run"
        assert g.returncode == 0, g.stdout + g.stderr
        rerun = json.loads(results(tmp_path)[-1].read_text())
        assert not rerun["pytest_env"].get("PYTEST_ADDOPTS"), "the gates re-run must drop PYTEST_ADDOPTS"
        assert {t["nodeid"].split("::")[-1] for t in rerun["tests"]} == {"test_ok", "test_other", "test_maybe",
                                                                         "test_fail"}
    # and a -k run
    for old in results(tmp_path):
        old.unlink()
    check(clone, env, "suite", "resprobe", "-k", "test_ok")
    check(clone, env, "gates", "PX")
    assert len(results(tmp_path)) == 2, "the -k run is ignored: gates re-run"


def test_expected_ids_decide_the_gate(make_clone, tmp_path):
    """Rule 2: the frozen expected-id list is exact: a listed id that is not in the evidence, or a collected id that is
    not listed, makes the gate FAIL with the ids printed."""
    clone, env = setup(make_clone, tmp_path, GATES_FILE)
    f = clone / "tests" / "contract" / "expected_ids" / "resprobe.json"
    assert f.exists(), "freeze-ids must write tests/contract/expected_ids/<suite>.json"
    ex = json.loads(f.read_text())
    assert ex["ids"] == sorted(ex["ids"]) and len(ex["ids"]) == 4 == ex["count"]
    assert ex["pyproject_sha256"] and "tests_conftest_sha256" in ex
    g = check(clone, env, "gates", "PF")
    assert g.returncode == 1, "test_fail passes by default but test_maybe is skipped: the gate must FAIL\n" + g.stdout
    assert "test_maybe" in g.stdout
    # make the gate pass: gate on two tests only; then perturb the list
    (clone / "orchestra" / "contracts" / "gates.yaml").write_text(GATES_OK)
    assert check(clone, env, "gates", "PX").returncode == 0
    full = [i for i in ex["ids"]]
    # (a) a listed id that is not collected
    ghost = "tests/contract/resprobe/test_resprobe.py::test_ok_ghost"
    f.write_text(json.dumps(dict(ex, ids=sorted(full + [ghost]), count=5)))
    (clone / "orchestra" / "contracts" / "gates.yaml").write_text(
        GATES_OK.replace("::test_ok\n", "::test_ok\n      - tests/contract/resprobe/test_resprobe.py::test_ok_ghost\n"))
    g = check(clone, env, "gates", "PX")
    assert g.returncode == 1 and "test_ok_ghost" in g.stdout, g.stdout
    assert gate_rows(tmp_path, "PX")["GX.1"]["result"] == "FAIL"
    # (b) a collected id that is not listed
    f.write_text(json.dumps(dict(ex, ids=[i for i in full if not i.endswith("::test_other")], count=3)))
    (clone / "orchestra" / "contracts" / "gates.yaml").write_text(GATES_OK)
    g = check(clone, env, "gates", "PX")
    rows = gate_rows(tmp_path, "PX")
    assert g.returncode == 1 and rows["GX.1"]["result"] == "FAIL", g.stdout
    # (c) no frozen file at all
    f.unlink()
    g = check(clone, env, "gates", "PX")
    assert g.returncode == 1 and "expected-id" in g.stdout, g.stdout


def test_non_default_data_roots_are_not_evidence(make_clone, tmp_path):
    """Rule 3: ORCHESTRA_DERIVED/RAW/GOLDEN/P0_DATASET are recorded; a run with one set is never evidence and the
    re-run made by `gates` drops them."""
    clone, env = setup(make_clone, tmp_path)
    for var in ("ORCHESTRA_DERIVED", "ORCHESTRA_RAW", "ORCHESTRA_GOLDEN", "ORCHESTRA_P0_DATASET"):
        value = "peru" if var == "ORCHESTRA_P0_DATASET" else str(tmp_path / "scratch-data")
        for old in results(tmp_path):
            old.unlink()
        check(clone, dict(env, **{var: value}), "suite", "resprobe")
        newest = json.loads(results(tmp_path)[-1].read_text())
        assert newest["data_env"][var] == value, f"{var} must be recorded"
        g = check(clone, dict(env, **{var: value}), "gates", "PX")
        assert len(results(tmp_path)) == 2, f"a run with {var} set must not be evidence"
        assert g.returncode == 0, g.stdout + g.stderr
        rerun = json.loads(results(tmp_path)[-1].read_text())
        assert all(v is None for k, v in rerun["data_env"].items() if k != "ORCHESTRA_RESULTS"), \
            "the gates re-run must drop the data variables"


def test_changed_data_manifest_or_config_hash_is_not_evidence(make_clone, tmp_path):
    """Rules 4 and 6: evidence whose recorded derived/golden manifest hash or config hash differs from the current
    one is rejected (shown by editing the recorded value of an otherwise valid results file)."""
    clone, env = setup(make_clone, tmp_path)
    check(clone, env, "suite", "resprobe")
    (r,) = results(tmp_path)
    good = json.loads(r.read_text())
    n = 1
    for field, bad in (("derived_manifest_sha256", "0" * 64), ("golden_manifest_sha256", "1" * 64),
                       ("config_sha256", {"tests/conftest.py": "2" * 64, "tests/contract/conftest.py": None,
                                          "pyproject.toml": None})):
        r.write_text(json.dumps(dict(good, **{field: bad})))
        check(clone, env, "gates", "PX")
        n += 1
        assert len(results(tmp_path)) == n, f"changed {field} must not be evidence"
        for extra in results(tmp_path)[1:]:
            extra.unlink()
        n = 1
    r.write_text(json.dumps(good))
    check(clone, env, "gates", "PX")
    assert len(results(tmp_path)) == 1, "the unmodified run is evidence"


def test_tree_fingerprint_change_is_not_evidence(make_clone, tmp_path):
    """Rule 5: evidence is tied to the tree fingerprint (git diff HEAD plus untracked files), not to a dirty flag."""
    clone, env = setup(make_clone, tmp_path)
    check(clone, env, "suite", "resprobe")
    check(clone, env, "gates", "PX")
    assert len(results(tmp_path)) == 1, "same tree: evidence reused"
    # an untracked file appears
    (clone / "untracked_note.txt").write_text("a")
    check(clone, env, "gates", "PX")
    assert len(results(tmp_path)) == 2, "a new untracked file changes the fingerprint"
    check(clone, env, "gates", "PX")
    assert len(results(tmp_path)) == 2
    # its content changes
    (clone / "untracked_note.txt").write_text("b")
    check(clone, env, "gates", "PX")
    assert len(results(tmp_path)) == 3, "untracked content is part of the fingerprint"
    # a tracked file changes (same dirty flag as before)
    gi = clone / "orchestra" / "contracts" / "gates.yaml"
    gi.write_text(gi.read_text() + "# edit\n")
    check(clone, env, "gates", "PX")
    assert len(results(tmp_path)) == 4, "a tracked-file edit changes the fingerprint although `dirty` stays true"
    fps = {json.loads(p.read_text())["tree_fp"] for p in results(tmp_path)}
    assert len(fps) == 4


def test_config_change_since_freeze_fails_the_gate(make_clone, tmp_path):
    """Rule 6 (I3-1): the frozen expected-id file stores the hashes of tests/conftest.py and pyproject.toml; a gate
    FAILs, with the reason printed, if they differ now."""
    clone, env = setup(make_clone, tmp_path)
    assert check(clone, env, "gates", "PX").returncode == 0
    py = clone / "pyproject.toml"
    py.write_text(py.read_text() + "\n# changed after freeze\n")
    g = check(clone, env, "gates", "PX")
    assert g.returncode == 1 and "pyproject.toml" in g.stdout, g.stdout
    assert gate_rows(tmp_path, "PX")["GX.1"]["result"] == "FAIL"
