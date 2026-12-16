"""P5a G4.2b gpu_reference_identity (tolerances.yaml P5a.G4.2b gpu_reference_identity; MERGE_SPEC v1.75 GB6 (1), v1.76 PW3, OPEN-95 (a)). Exact: abs 0, rel 0, NaN by bit pattern.

The regression lock of the backend move and of every performance change: the GPU build at the Phase 5 head equals fixture F-G2 (~/data/golden/p5x/gpu_ref_fixw/, continuity + fixw, the same
runs at tag gate-P4 on the GPU, same device, same build options) bit for bit per particle_id:
  (1) the G4.1 day10 run (W10, the p0 golden 10k set, 60 segments of 14,400 s, default config (continuity + fixw), no PARCELS_KELP_CAPACITY; run in this process exactly as
      tests/contract/gpu/test_g41_trajectory.gpu_run): lon, lat, z, kelp_status, failure_reason at every output time, and the final kelp_state;
  (2) the G4.2 restart case (i) (tests/contract/runloop/scripts/ck13_driver.py --case w10k, one process each for U: step 0 -> 720; i1: 0 -> 360 + checkpoint;
      i2: resumed 360 -> 720; PARCELS_KELP_DEVICE = cuda): the state dumps at step 720 of U and of i2 equal F-G2's U_s720.npz and i2_s720.npz member by member;
  (3) the GPU RNG uniforms (and the hash and normals) of F-R's keys (~/data/golden/p4/kelp_rng/keys.npy) equal F-G2's rng/*.npy.
Reported, not gated (OPEN-95 (a), AC2): n_bit_identical against F-C2 (the CPU run) per output time, and the Parcels `state` agreement with F-G.
The tests of the test: one value moved by one ulp in a copy of a result is reported naming the id.
"""
import functools
import sys
from pathlib import Path

import numpy as np

import p2lib
import parcels.gpu.cuda.interfaces as ci
import parcels.kelp.run.interfaces as ri
import _gpulib as G
import _g42lib as L
import _streamlib as S

RUNLOOP = Path(__file__).resolve().parents[1] / "runloop"
sys.path.insert(0, str(RUNLOOP))
import _rl  # noqa: E402

DRIVER = RUNLOOP / "scripts" / "ck13_driver.py"
N_STEPS = 720
COLS = ("lon", "lat", "z", "kelp_status", "failure_reason")


# ------------------------------------------------------------------------------------------------------------- (1) the day10 run
@S.cached
def day10() -> dict:
    """The 60-segment GPU run -> {"device", "states": {seg: columns by particle_id}, "loads"}; host data only."""
    import parcels.gpu.device.interfaces as di
    rel = p2lib.release_set()
    pset = p2lib.make_pset(p2lib.shared_fieldset(), rel[:, 0], rel[:, 1], rel[:, 2])
    states = {}
    tmp = S.scratch("g42b_day10_")
    try:
        with G.gpu_run_env(tmp):
            device = G.device_name_of_run()
            for seg in range(1, G.N_SEG + 1):
                pset.execute([ri.AdvectionRK4_3D_KELP], dt=G.DT, runtime=G.SEGMENT_S, verbose_progress=False)
                states[seg] = G.state_by_id(pset)
            loads = tuple(di.kelp_prefetch_stats(pset).loads)
    finally:
        del pset
        S.release_parent_context()
    return {"device": device, "states": states, "loads": loads}


def _fg_at(seg: int) -> dict:
    f = S.fg_npz("day10_w10_10k.npz")
    k = np.nonzero(f["time"] == float(seg) * G.SEGMENT_S)[0]
    assert len(k) == 1, f"no F-G output time at t = {seg * G.SEGMENT_S} s"
    return {c: f[c][int(k[0])] for c in ("particle_id", "lon", "lat", "z", "kelp_status", "failure_reason", "state")}


def test_the_tolerance_entry_is_exact_and_the_fixture_is_the_gate_p4_build_with_its_self_checks_passed():
    assert not S.exact_entry_problems(S.tol("P5a", "G4.2b", "gpu_reference_identity")), S.exact_entry_problems(S.tol("P5a", "G4.2b", "gpu_reference_identity"))
    prov = S.fg_provenance()
    assert prov["code"]["tag"] == "gate-P4" and len(prov["code"]["commit"]) == 40
    assert prov["self_checks_all_ok"] is True, "F-G's own self-checks (second run == first, within day10 of F-C2, restart i2 == U, RNG vs F-R) must have passed"


def test_gb6_1_the_day10_run_equals_f_g_bit_for_bit_at_every_output_time(record_property):
    run = day10()
    f = S.fg_npz("day10_w10_10k.npz")
    assert run["device"] == "cuda"
    assert len(run["states"]) == G.N_SEG and f["lon"].shape == (G.N_SEG, p2lib.N_PART)
    assert [float(s) * G.SEGMENT_S for s in run["states"]] == [float(t) for t in f["time"]], "the segment end times must equal F-G's output times by value"
    bad = {}
    for seg in range(1, G.N_SEG + 1):
        g, r = run["states"][seg], _fg_at(seg)
        probs = G.match_problems(g["particle_id"], r["particle_id"]) or S.final_state_problems(G.by_id(g, r["particle_id"]), r, COLS)
        if probs:
            bad[int(seg * G.SEGMENT_S)] = probs
    record_property("n_times_compared", G.N_SEG)
    record_property("n_times_with_differences", len(bad))
    assert not bad, {t: p for t, p in list(bad.items())[:3]}


def test_gb6_1_the_final_kelp_state_equals_f_g_bit_for_bit(record_property):
    run = day10()
    g = G.by_id(run["states"][G.N_SEG], np.arange(p2lib.N_PART))
    fin = S.fg_npz("day10_final_kelp_state.npz")
    last = _fg_at(G.N_SEG)
    assert np.array_equal(fin["particle_id"], np.arange(p2lib.N_PART)) and not S.final_state_problems(fin, last, COLS + ("state",)), (
        "F-G's final kelp_state file must equal the last row of its trajectory file (fixture consistency)")
    probs = S.final_state_problems(g, fin, COLS)
    record_property("final_state_state_column_differing", int((g["state"] != fin["state"]).sum()))
    assert not probs, probs


def test_reported_n_bit_identical_against_f_c_and_the_parcels_state_agreement(record_property):
    run = day10()
    ref = G.cref2("traj/w10_10k.npz")
    m = p2lib.subset_masks()["main"]
    n_state = 0
    for seg in range(1, G.N_SEG + 1):
        k = int(np.nonzero(ref["time"] == float(seg) * G.SEGMENT_S)[0][0])
        gi = G.by_id(run["states"][seg], ref["particle_id"][k])
        t = int(seg * G.SEGMENT_S)
        record_property(f"t{t}.n_bit_identical_vs_F_C2", G.n_bit_identical(gi["lon"], gi["lat"], gi["z"], ref["lon"][k], ref["lat"][k], ref["z"][k]))
        record_property(f"t{t}.main.n_bit_identical_vs_F_C2", G.n_bit_identical(gi["lon"][m], gi["lat"][m], gi["z"][m], ref["lon"][k][m], ref["lat"][k][m],
                                                                               ref["z"][k][m]))
        n_state += int((_fg_at(seg)["state"] != gi["state"]).sum())
    record_property("n_state_differs_vs_F_G", n_state)
    assert len(run["loads"]) > 0


def test_the_comparison_reports_one_value_moved_by_one_ulp_naming_the_id():
    r = _fg_at(G.N_SEG)
    planted = {c: np.array(v) for c, v in r.items()}
    planted["lon"][1234] = np.nextafter(planted["lon"][1234], np.inf)
    probs = S.final_state_problems(planted, r, COLS)
    assert len(probs) == 1 and "lon" in probs[0] and "1234" in probs[0], probs
    assert not S.final_state_problems(r, r, COLS)
    planted2 = {c: np.array(v) for c, v in r.items()}
    planted2["failure_reason"][77] += 1
    assert "failure_reason" in " ".join(S.final_state_problems(planted2, r, COLS))


# ------------------------------------------------------------------------------------------------------------- (2) restart case (i)
@functools.cache
def restart_case_i() -> dict:
    """U, i1, i2 of the CK13 case (i) in separate processes on the GPU build (the plan of tests/contract/gpu/test_g42_restart.case_i_ii, without its case (ii))."""
    with G.env_vars(PARCELS_KELP_DEVICE="cuda"):
        assert G.device_name_of_run() == "cuda"          # a build without the device module fails here, before minutes of stepping
    out = _rl.scratch("g42b_ck13_w10k")
    plan = [("U", 0, N_STEPS, None, None), ("i1", 0, 360, None, "i1_ckpt.npz"), ("i2", 360, N_STEPS, "i1_ckpt.npz", None)]
    rc, tail, failed = {}, {}, False
    for tag, frm, to, cin, cout in plan:
        if failed:
            rc[tag], tail[tag] = None, "not run: an earlier process of the case failed"
            continue
        args = ["--case", "w10k", "--tag", tag, "--out", out, "--from-step", frm, "--to-step", to]
        if cin:
            args += ["--ckpt-in", out / cin]
        if cout:
            args += ["--ckpt-out", out / cout]
        r = S.run_child(DRIVER, args)
        rc[tag], tail[tag] = r["rc"], r["tail"]
        failed = r["rc"] != 0
    return {"out": out, "rc": rc, "tail": tail}


def _need(res, *tags):
    for t in tags:
        assert res["rc"][t] == 0, f"driver process {t} did not succeed:\n{res['tail'][t]}"


def test_gb6_1_restart_case_i_unbroken_run_final_state_equals_f_g_member_by_member(record_property):
    res = restart_case_i()
    _need(res, "U")
    got, ref = _rl.load_dump(res["out"] / f"U_s{N_STEPS}.npz"), _rl.load_dump(S.FG_DIR / "restart_i" / f"U_s{N_STEPS}.npz")
    record_property("n_members", len(ref))
    bad = _rl.dump_differences(got, ref)
    assert got["clock_i8"][0] == N_STEPS and got["soa__particle_id"].size >= p2lib.N_PART
    assert not bad, f"members of U's state at step {N_STEPS} that differ from F-G bit for bit: {bad}"


def test_gb6_1_restart_case_i_resumed_run_final_state_equals_f_g_member_by_member(record_property):
    res = restart_case_i()
    _need(res, "i1", "i2")
    got, ref = _rl.load_dump(res["out"] / f"i2_s{N_STEPS}.npz"), _rl.load_dump(S.FG_DIR / "restart_i" / f"i2_s{N_STEPS}.npz")
    bad = _rl.dump_differences(got, ref)
    assert got["clock_i8"][0] == N_STEPS
    assert not bad, f"members of i2's state at step {N_STEPS} that differ from F-G bit for bit: {bad}"


# ------------------------------------------------------------------------------------------------------------- (3) the RNG uniforms
@functools.cache
def rng_gpu() -> dict:
    keys = np.ascontiguousarray(L.fr("keys"))
    h = ci.rng_hash(keys)
    u1, u2 = ci.rng_uniforms(h)
    g1, g2 = ci.rng_normals(h)
    return {"h": h, "u1": u1, "u2": u2, "g1": g1, "g2": g2}


def test_gb6_1_the_gpu_rng_hash_uniforms_and_normals_of_the_f_r_keys_equal_f_g_bit_for_bit(record_property):
    g = rng_gpu()
    bad = {}
    for name in ("h", "u1", "u2", "g1", "g2"):
        ref = S.fg_rng(name)
        if g[name].dtype != ref.dtype or g[name].shape != ref.shape:
            bad[name] = f"dtype / shape {g[name].dtype} {g[name].shape} != {ref.dtype} {ref.shape}"
            continue
        n = int((L.col_bits(g[name]) != L.col_bits(ref)).sum())
        record_property(f"{name}_differing_vs_F_G", n)
        if n:
            bad[name] = f"{n} of {len(ref)} differ"
    assert not bad, bad
    assert g["h"].shape == (1_000_000,)
