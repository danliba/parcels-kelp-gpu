"""G0.1b (P4a): A7-1 overrides are recorded and rejected (MERGE_SPEC v1.63 OV1-OV5; tolerances.yaml P4a.G0.1b overrides).

check.py records ORCHESTRA_FORK_PACKAGE / _LOCKDIR / _PIXI_ENV / _RESULTS and three self-checks in every results JSON; in
canonical mode `reject_reason` refuses a record with an override, a failed self-check or without the fields; a nested
scratch-clone run (clone_env sets all four, p0lib.py) is SCRATCH mode: it prints so, keeps its PASS verdicts and is never
evidence. The reject cases call `reject_reason` in process with the four variables removed by monkeypatch (and lock.LOCKDIR
and sys.prefix set to their defaults); one scratch-clone run covers the rest (G0.1's 60 s budget)."""
import importlib.util
import json
import sys
from pathlib import Path

import pytest

from p0lib import REPO, clone_env, run, write_probe

VARS = ("ORCHESTRA_FORK_PACKAGE", "ORCHESTRA_LOCKDIR", "ORCHESTRA_PIXI_ENV", "ORCHESTRA_RESULTS")
MAN = {"derived_manifest_sha256": "d", "golden_manifest_sha256": "g"}


def load_check():
    spec = importlib.util.spec_from_file_location("p4t3_check_mod", REPO / "tests" / "check.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def clean_record():
    """A complete record of a canonical run, written out from OV1 (not from check.py)."""
    return {"commit": "c0", "branch": "b0", "kexpr": None, "dataset": "peru", "pytest_env": {}, "pytest_cmd": [],
            "data_env": {}, "tree_fp": "fp", "tree_fp_end": "fp", "config_sha256": {"x": "1"},
            "derived_manifest_sha256": "d", "golden_manifest_sha256": "g", "exitstatus": 0, "seq": 1,
            "tests": [{"nodeid": "tests/contract/s/test_s.py::test_a", "outcome": "passed", "duration": 0.1}],
            "orchestra_env": {k: None for k in VARS},
            "self_checks": {"fork_origin": str(REPO / "src" / "parcels" / "__init__.py"), "fork_from_checkout": True,
                            "lockdir": str(Path.home() / ".orchestra-locks"), "lockdir_default": True,
                            "prefix": str(REPO / ".pixi" / "envs" / "default"), "prefix_default": True}}


def reject(mod, rec):
    return mod.reject_reason(rec, "c0", "b0", "fp", {"x": "1"}, MAN)


@pytest.fixture
def canonical(monkeypatch):
    """check.py module whose own environment is canonical: the four variables unset, lock.LOCKDIR and sys.prefix the
    defaults (so the case does not depend on the mode the suite itself runs in)."""
    for k in VARS:
        monkeypatch.delenv(k, raising=False)
    mod = load_check()
    monkeypatch.setattr(sys.modules["lock"], "LOCKDIR", Path.home() / ".orchestra-locks")
    monkeypatch.setattr(sys, "prefix", str(mod.MAIN / ".pixi" / "envs" / "default"))
    return mod


def test_canonical_mode_accepts_a_clean_record_and_refuses_every_override(canonical):
    """OV3 (canonical mode): a complete clean record is accepted; each variable set, fork_from_checkout false,
    lockdir_default false, prefix_default false and a record without orchestra_env / self_checks are each refused,
    the reason naming the item."""
    assert reject(canonical, clean_record()) is None
    for var in VARS:
        rec = clean_record()
        rec["orchestra_env"][var] = "/somewhere"
        why = reject(canonical, rec)
        assert why and var in why, (var, why)
    for item in ("fork_from_checkout", "lockdir_default", "prefix_default"):
        rec = clean_record()
        rec["self_checks"][item] = False
        why = reject(canonical, rec)
        assert why and item in why, (item, why)
    for field in ("orchestra_env", "self_checks"):
        why = reject(canonical, {k: v for k, v in clean_record().items() if k != field})
        assert why and field in why and "older file" in why, (field, why)
    # the silent path of the audit: ORCHESTRA_FORK_PACKAGE pointing elsewhere hides a fork imported from outside the
    # checkout from pytest_results.py:24-27; check.py's own find_spec self-check is what refuses it
    rec = clean_record()
    rec["orchestra_env"]["ORCHESTRA_FORK_PACKAGE"] = "p0_no_such_fork_package"
    rec["self_checks"]["fork_from_checkout"] = False
    assert reject(canonical, rec)


def test_canonical_mode_is_decided_by_the_environment_and_the_defaults(monkeypatch, canonical):
    """OV2: canonical iff the four variables are unset and lockdir / prefix are the defaults; the mode line says so."""
    assert canonical.current_mode()[0] == "canonical"
    assert canonical.mode_line() == "[check] mode: canonical"
    for var in VARS:
        monkeypatch.setenv(var, "/x")
        mode, why = canonical.current_mode()
        assert mode == "scratch" and any(var in w for w in why), (var, mode, why)
        assert canonical.mode_line().startswith("[check] mode: SCRATCH (not gate evidence):")
        monkeypatch.delenv(var)
    monkeypatch.setattr(sys.modules["lock"], "LOCKDIR", Path("/nonexistent/locks"))
    assert canonical.current_mode()[0] == "scratch"


def test_scratch_mode_refuses_a_record_with_other_overrides_and_keeps_the_other_rules(monkeypatch, canonical):
    """OV3 (scratch mode): a record whose orchestra_env equals this process's values is accepted, one with other values
    is refused ("other overrides"); every other rule is unchanged (a record without the fields is still an older file)."""
    mine = {"ORCHESTRA_FORK_PACKAGE": "p0_no_such_fork_package", "ORCHESTRA_LOCKDIR": "/tmp/p4t3-locks",
            "ORCHESTRA_PIXI_ENV": "/tmp/p4t3-env", "ORCHESTRA_RESULTS": "/tmp/p4t3-results"}
    for k, v in mine.items():
        monkeypatch.setenv(k, v)
    assert canonical.current_mode()[0] == "scratch"
    rec = clean_record()
    rec["orchestra_env"] = dict(mine)
    rec["self_checks"].update(lockdir_default=False, prefix_default=False)        # a scratch clone's own self-checks
    assert reject(canonical, rec) is None
    other = dict(rec, orchestra_env=dict(mine, ORCHESTRA_RESULTS="/tmp/elsewhere"))
    why = reject(canonical, other)
    assert why and "other overrides" in why, why
    why = reject(canonical, dict(rec, orchestra_env={k: None for k in VARS}))      # a canonical record is not mine
    assert why and "other overrides" in why, why
    why = reject(canonical, {k: v for k, v in rec.items() if k != "orchestra_env"})
    assert why and "orchestra_env" in why
    assert "made with -k" == reject(canonical, dict(rec, kexpr="x"))
    assert "incomplete run" in reject(canonical, dict(rec, exitstatus=-9, tests=[]))


GATES = ("PX:\n  GX.1:\n    kind: P\n    suite: ovprobe\n    gpu: false\n    tests:\n"
         "      - tests/contract/ovprobe/test_ovprobe.py\n")


def test_scratch_clone_run_records_overrides_prints_scratch_and_keeps_its_pass(make_clone, tmp_path):
    """OV1 / OV2 / OV3: one scratch-clone `check.py suite` run records the four clone_env values and the self-checks
    (fork_from_checkout true), prints "mode: SCRATCH" first, stores the mode; its nested `gates` reuses that record and
    PASSes with SCRATCH printed; a record planted with other overrides is not evidence for it."""
    clone = make_clone()
    write_probe(clone, "ovprobe", "def test_ok():\n    pass\n")
    (clone / "orchestra" / "contracts" / "gates.yaml").write_text(GATES)
    env = clone_env(tmp_path)
    check = [clone / "orchestra" / "bin" / "run", "python", "tests/check.py"]
    run(check + ["freeze-ids", "ovprobe"], clone, env=env, check=True)
    p = run(check + ["suite", "ovprobe"], clone, env=env)
    assert p.returncode == 0, p.stdout + p.stderr
    assert p.stdout.splitlines()[0].startswith("[check] mode: SCRATCH (not gate evidence)"), p.stdout
    (rf,) = (tmp_path / "results" / "ovprobe").glob("*.json")
    rec = json.loads(rf.read_text())
    assert rec["orchestra_env"] == {"ORCHESTRA_FORK_PACKAGE": env["ORCHESTRA_FORK_PACKAGE"],
                                    "ORCHESTRA_LOCKDIR": env["ORCHESTRA_LOCKDIR"],
                                    "ORCHESTRA_PIXI_ENV": env["ORCHESTRA_PIXI_ENV"],
                                    "ORCHESTRA_RESULTS": env["ORCHESTRA_RESULTS"]}, rec.get("orchestra_env")
    sc = rec["self_checks"]
    for key in ("fork_origin", "fork_from_checkout", "lockdir", "lockdir_default", "prefix", "prefix_default"):
        assert key in sc, key
    assert sc["fork_from_checkout"] is True and Path(sc["fork_origin"]).is_relative_to(clone / "src"), sc
    assert sc["lockdir"] == env["ORCHESTRA_LOCKDIR"] and sc["lockdir_default"] is False
    assert sc["prefix_default"] is False                   # the clone's own checkout is its <main>
    assert str(rec["mode"]).lower() == "scratch"
    g = run(check + ["gates", "PX"], clone, env=env)
    assert g.returncode == 0, g.stdout + g.stderr
    assert g.stdout.splitlines()[0].startswith("[check] mode: SCRATCH"), g.stdout
    assert "GX.1" in g.stdout and "PASS" in g.stdout
    gj = json.loads(next((tmp_path / "results").glob("gates-PX-*.json")).read_text())
    assert str(gj["mode"]).lower() == "scratch"
    assert {r["gate"]: r["result"] for r in gj["gates"]} == {"GX.1": "PASS"}
    assert gj["gates"][0]["evidence_file"] == str(rf)      # the recorded run was the evidence: no second run
    assert len(list((tmp_path / "results" / "ovprobe").glob("*.json"))) == 1
    # scratch mode, planted record with other overrides, newest by seq and name: not evidence, the gate re-runs
    planted = dict(rec, orchestra_env=dict(rec["orchestra_env"], ORCHESTRA_RESULTS="/tmp/elsewhere"),
                   seq=rec["seq"] + 100)
    (rf.parent / f"{planted['seq']:010d}-planted.json").write_text(json.dumps(planted))
    rf.unlink()
    g = run(check + ["gates", "PX"], clone, env=env)
    assert g.returncode == 0, g.stdout + g.stderr
    files = sorted((tmp_path / "results" / "ovprobe").glob("*.json"))
    assert len(files) == 2, [f.name for f in files]         # the planted one was refused; a fresh run was made
    gj = json.loads(next((tmp_path / "results").glob("gates-PX-*.json")).read_text())
    assert gj["gates"][0]["evidence_file"] != str(rf.parent / f"{planted['seq']:010d}-planted.json")
