"""G0.1: `check.py suite <name>` runs in < 60 s on the test piece (tolerances.yaml P0.G0.1: gated on the WARM run, cold
run reported; lock wait time subtracted) for each of harness (-k "not g01"), data and mesh. The nested runs use a scratch
ORCHESTRA_RESULTS so their piece / -k results never become gate evidence (gates.yaml G0.1 note)."""
import json
import os
import subprocess
import sys
import time

import pytest
import yaml

from p0lib import REPO

LIMIT = yaml.safe_load((REPO / "orchestra" / "contracts" / "tolerances.yaml").read_text())["P0"]["G0.1"][
    "suite_wall_time"]["abs"]
SUITES = [("harness", 'not g01'), ("data", None), ("mesh", None)]


def nested(name, kexpr, results_dir):
    # scratch locks too (P4-T3): `data` is a heavy suite since D-097 (exclusive machine lock), and this test runs inside a
    # harness run that holds the machine lock shared, so a nested run on the real locks waits for its own parent forever
    # (MP3); the nested runs never touch the real locks, as the G0.6 / G0.6a scratch clones do
    env = dict(os.environ, ORCHESTRA_RESULTS=str(results_dir), ORCHESTRA_P0_DATASET="piece",
               ORCHESTRA_LOCKDIR=str(results_dir.parent / "locks"))
    env.pop("ORCHESTRA_RESULTS_FILE", None)
    cmd = [sys.executable, "tests/check.py", "suite", name] + (["-k", kexpr] if kexpr else [])
    t0 = time.perf_counter()                                   # TM1 (D-098 (2)): a duration
    p = subprocess.run(cmd, cwd=REPO, env=env, capture_output=True, text=True, timeout=600)
    wall = time.perf_counter() - t0
    files = sorted((results_dir / name).glob("*.json"))
    assert files, f"no results JSON written for {name}:\n{p.stdout[-2000:]}\n{p.stderr[-2000:]}"
    data = json.loads(files[-1].read_text())
    assert data["exitstatus"] != 4, f"{name}: plugin/usage refusal\n{p.stdout[-2000:]}"
    return data, wall


@pytest.mark.parametrize("name,kexpr", SUITES, ids=[s[0] for s in SUITES])
def test_suite_under_limit_warm(name, kexpr, tmp_path, record_property):
    results_dir = tmp_path / "results"
    cold, cold_wall = nested(name, kexpr, results_dir)         # cold: reported, not gated
    warm, warm_wall = nested(name, kexpr, results_dir)         # warm: gated
    cold_s = cold["elapsed_s"] - cold["lock_wait_s"]
    warm_s = warm["elapsed_s"] - warm["lock_wait_s"]
    record_property("suite", name)
    record_property("k_expression", kexpr)
    record_property("dataset", "piece")
    record_property("cold_elapsed_s", round(cold_s, 2))
    record_property("warm_elapsed_s", round(warm_s, 2))
    record_property("cold_lock_wait_s", cold["lock_wait_s"])
    record_property("warm_lock_wait_s", warm["lock_wait_s"])
    record_property("limit_s", LIMIT)
    assert warm["kexpr"] == kexpr and warm["dataset"] == "piece"
    assert warm["tests"], f"{name}: the warm run collected no tests"
    assert warm_s < LIMIT, f"{name}: warm run {warm_s:.1f} s (cold {cold_s:.1f} s) >= {LIMIT} s"
