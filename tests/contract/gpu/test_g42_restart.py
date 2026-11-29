"""G4.2 gpu_restart_continuation (tolerances.yaml P4.G4.2 gpu_restart_continuation; MERGE_SPEC v1.54 RD4, v1.59 RR3, v1.34 CK13 (1)-(4)). Exact: abs 0, rel 0, NaN by pattern.

The CK13 comparison of the CPU suite (tests/contract/runloop/test_g33_continuation.py) on the GPU build: every run is a separate process of the same driver
(tests/contract/runloop/scripts/ck13_driver.py, through orchestra/bin/run) with PARCELS_KELP_DEVICE = cuda; the parent holds no CUDA context while a
child runs (its context is closed first, CX5). Run U unbroken; run C = segment 1 -> write_checkpoint -> NEW process -> resume_from_checkpoint -> segment 2.
Compared bit for bit: (1) the whole SoA of U and C at t_end, (2) Parcels' particle data and _pos64, (3) kelp_run_clock and the release queue, (4) the output
rows (U's rows with t <= tc equal file A's, U's rows with t >= tc equal file B's; for tc off the output grid B equals the in-process split control's second file).
  case (i)   tc = step 360 (day 5);   case (ii) tc = step 361 (the in-kernel blend restarts from t, FK4);   case (iii) the SL8 scenario, checkpoints at day 2 and 4.
The test of the test: the step-361 checkpoint with one stored lon moved by one ulp in one slot makes (1) fail.
The records built after a resume are not compared (the GPU load order is G4.1's, RT3 / RT8).
"""
import functools
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

import p2lib
import _gpulib as G
import _g42lib as L

RUNLOOP = Path(__file__).resolve().parents[1] / "runloop"
sys.path.insert(0, str(RUNLOOP))
import _rl  # noqa: E402

DRIVER = RUNLOOP / "scripts" / "ck13_driver.py"
N_STEPS = 720


def _gpu_driver(args, timeout=5400.0):
    env = {k: v for k, v in os.environ.items() if not k.startswith("PARCELS_KELP_")}
    env["PARCELS_KELP_DEVICE"] = "cuda"
    return subprocess.run([str(G.REPO / "orchestra" / "bin" / "run"), "python", str(DRIVER), *[str(a) for a in args]],
                          cwd=str(G.REPO), env=env, capture_output=True, text=True, timeout=timeout)


def _chain(name, case, plan, before=None):
    """plan = [(tag, from, to, ckpt_in, ckpt_out, cuts)] run in order in separate processes (stop after the first failure); `before[tag]` is a
    callable(out_dir) run in this process just before that child (it makes a planted input)."""
    # the first call of the case: a build without the device module fails here, before minutes of stepping (the stub class)
    with G.env_vars(PARCELS_KELP_DEVICE="cuda"):
        assert G.device_name_of_run() == "cuda"
    G.release_parent_context()
    out = _rl.scratch(name)
    rc, tail, failed = {}, {}, False
    for tag, frm, to, cin, cout, cuts in plan:
        if failed:
            rc[tag], tail[tag] = None, "not run: an earlier process of the case failed"
            continue
        if before and tag in before:
            before[tag](out)
        args = ["--case", case, "--tag", tag, "--out", out, "--from-step", frm, "--to-step", to]
        if cin:
            args += ["--ckpt-in", out / cin]
        if cout:
            args += ["--ckpt-out", out / cout]
        if cuts:
            args += ["--cuts", *cuts]
        p = _gpu_driver(args)
        rc[tag], tail[tag] = p.returncode, _rl.driver_tail(p)
        failed = p.returncode != 0
    return {"out": out, "rc": rc, "tail": tail}


def _plant_one_ulp(out):
    m = _rl.npz_members(out / "ii1_ckpt.npz")
    lon = np.array(m["soa__lon"])
    slot = int(np.nonzero(m["soa__slot_state"] != 0)[0][5])
    lon[slot] = np.nextafter(lon[slot], np.inf)
    _rl.rewrite_npz(out / "ii1_ckpt.npz", out / "ii1m_ckpt.npz", replace={"soa__lon": lon})


@functools.cache
def case_i_ii():
    plan = [("U", 0, N_STEPS, None, None, ()),
            ("ctl", 0, N_STEPS, None, None, (361,)),
            ("i1", 0, 360, None, "i1_ckpt.npz", ()), ("i2", 360, N_STEPS, "i1_ckpt.npz", None, ()),
            ("ii1", 0, 361, None, "ii1_ckpt.npz", ()), ("ii2", 361, N_STEPS, "ii1_ckpt.npz", None, ()),
            ("ii2m", 361, N_STEPS, "ii1m_ckpt.npz", None, ())]
    return _chain("g42_ck13_w10k", "w10k", plan, before={"ii2m": _plant_one_ulp})


@functools.cache
def case_iii():
    plan = [("U3", 0, 432, None, None, ()),
            ("s1", 0, 144, None, "s1_ckpt.npz", ()),
            ("s2", 144, 288, "s1_ckpt.npz", "s2_ckpt.npz", ()),
            ("s3", 288, 432, "s2_ckpt.npz", None, ())]
    return _chain("g42_ck13_sl8", "sl8", plan)


def need(res, *tags):
    for t in tags:
        assert res["rc"][t] == 0, f"driver process {t} did not succeed:\n{res['tail'][t]}"


def dump(res, tag, step):
    return _rl.load_dump(res["out"] / f"{tag}_s{step}.npz")


def groups(res, tag, call=0):
    return _rl.read_groups(res["out"] / f"{tag}_call{call}.parquet")


def compare_groups(ga, gb, label):
    assert len(ga) == len(gb), f"{label}: {len(ga)} row groups vs {len(gb)}"
    for i, (x, y) in enumerate(zip(ga, gb)):
        why = _rl.groups_equal(x, y)
        assert why is None, f"{label}: row group {i}: {why}"


def same_states(a, b, label):
    bad = _rl.dump_differences(a, b)
    assert not bad, f"{label}: members that differ bit for bit: {bad}"


# ------------------------------------------------------------------------------------------------- case (i)
def test_case_i_final_state_equals_the_unbroken_gpu_run_bit_for_bit():
    res = case_i_ii()
    need(res, "U", "i1", "i2")
    u, c = dump(res, "U", N_STEPS), dump(res, "i2", N_STEPS)
    assert u["soa__particle_id"].size >= 10000 and u["clock_i8"][0] == N_STEPS
    same_states(u, c, "SoA / Parcels data / _pos64 / clock / queue, U vs C (tc = step 360)")
    assert {f"soa__{f}" for f in p2lib.SOA_FIELDS} <= set(u) and {"pos64__x", "pos64__y", "pos64__z"} <= set(u)
    assert any(k.startswith("pdata__") for k in u) and "queue__particle_id" in u


def test_case_i_output_rows_before_and_after_tc_equal_the_unbroken_runs():
    res = case_i_ii()
    need(res, "U", "i1", "i2")
    su, gu = groups(res, "U")
    sa, ga = groups(res, "i1")
    sb, gb = groups(res, "i2")
    assert su == sa == sb and "kelp_status" in [n for n, _ in su]
    assert len(gu) == 61 and len(ga) == 31 and len(gb) == 31
    compare_groups(gu[:31], ga, "U (t <= tc) vs A")
    compare_groups(gu[30:], gb, "U (t >= tc) vs B")


def test_case_i_the_unbroken_run_really_ran_on_the_gpu_build():
    res = case_i_ii()
    need(res, "U", "i1", "i2")
    import parcels.kelp.io.interfaces as kio
    for ck in ("i1_ckpt.npz",):
        build = kio.read_checkpoint(res["out"] / ck).meta.get("build")
        assert build is not None and build["device"] == "cuda", build


# ------------------------------------------------------------------------------------------------- case (ii)
def test_case_ii_final_state_equals_the_unbroken_run_and_the_in_process_control():
    res = case_i_ii()
    need(res, "U", "ctl", "ii1", "ii2")
    u, ctl, c = dump(res, "U", N_STEPS), dump(res, "ctl", N_STEPS), dump(res, "ii2", N_STEPS)
    same_states(u, ctl, "in-process split U' vs U (control)")
    same_states(u, c, "checkpointed run C (tc = step 361) vs U")
    mid = dump(res, "ctl", 361)
    assert mid["clock_i8"][0] == 361 and mid["clock_f8"][2] == 361 * 1200.0
    same_states(mid, dump(res, "ii1", 361), "state at tc: control vs the first segment of C")


def test_case_ii_output_rows_o13():
    res = case_i_ii()
    need(res, "U", "ctl", "ii1", "ii2")
    _, gu = groups(res, "U")
    _, ga = groups(res, "ii1")
    _, gb = groups(res, "ii2")
    _, gc1 = groups(res, "ctl", 0)
    _, gc2 = groups(res, "ctl", 1)
    assert len(ga) == 31 and len(gb) == 30 and len(gc2) == 30
    compare_groups(gu[:31], ga, "U (t <= tc) vs A")
    compare_groups(gc1, ga, "control file 1 vs A")
    compare_groups(gc2, gb, "B vs the control's second file")
    assert float(gb[0]["t"][0]) == 361 * 1200.0


def test_case_ii_test_of_the_test_one_ulp_in_the_stored_lon_makes_the_state_comparison_fail():
    res = case_i_ii()
    need(res, "U", "ii1", "ii2", "ii2m")
    u, ok, planted = dump(res, "U", N_STEPS), dump(res, "ii2", N_STEPS), dump(res, "ii2m", N_STEPS)
    assert not _rl.dump_differences(u, ok), "the unplanted resume must equal U for the plant to mean anything"
    bad = _rl.dump_differences(u, planted)
    assert bad, "a checkpoint with one lon moved by one ulp resumed to a state equal to U: the comparison cannot fail"


# ------------------------------------------------------------------------------------------------- case (iii)
def test_case_iii_state_at_each_restart_and_at_the_end_equals_the_unbroken_run():
    res = case_iii()
    need(res, "U3", "s1", "s2", "s3")
    for tag, step in (("s1", 144), ("s2", 288), ("s3", 432)):
        same_states(dump(res, "U3", step), dump(res, tag, step), f"unbroken run vs chain at step {step}")


def test_case_iii_daily_output_files_equal_group_by_group_and_the_scenario_has_its_content():
    res = case_iii()
    need(res, "U3", "s1", "s2", "s3")
    chain = [("s1", 0), ("s1", 1), ("s2", 0), ("s2", 1), ("s3", 0), ("s3", 1)]
    for day, (tag, call) in enumerate(chain):
        su, gu = groups(res, "U3", day)
        sc, gc = groups(res, tag, call)
        assert su == sc and len(gu) == 5
        compare_groups(gu, gc, f"day {day}: unbroken vs chain ({tag} call {call})")
    import parcels.kelp.io.interfaces as kio
    import parcels.kelp.run.interfaces as ri
    ck1 = kio.read_checkpoint(res["out"] / "s1_ckpt.npz")
    ck2 = kio.read_checkpoint(res["out"] / "s2_ckpt.npz")
    assert ck1.clock.step_next == 144 and ck2.clock.step_next == 288 and ck1.clock.capacity == 400
    assert ck1.queue.particle_id.size > 0 and int((ck1.soa.slot_state == ri.SlotState.RETIRED).sum()) > 0
    assert kio.read_checkpoint(res["out"] / "s2_ckpt.npz").meta["build"]["device"] == "cuda", "the resumed run's checkpoint is a GPU checkpoint"
