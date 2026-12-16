"""G4.1 edge_codes (tolerances.yaml P4.G4.1 edge_codes; MERGE_SPEC v1.58 CR4 (R-009), CR6, v1.40 SC1, SC2 on the GPU build).

The 108 F-E edge cases (~/data/golden/p2/kelp_edge/cases.npz: start lon, lat, z, t = 0 or 2400 s for the two S10 cases) go through
`ParticleSet.execute([AdvectionRK4_3D_KELP, recorder], dt = 1200 s, runtime = 3600 s, output_file outputdt = 1200 s)` on the GPU build
(PARCELS_KELP_DEVICE = "cuda", parity config: continuity + residual + parity = true, PX5, TF36), as P3.G3.2b edge_counts_execute does on the CPU build; reference F-C edge/fe_execute.npz (the fork CPU
build at tag gate-P3, CR1). Gated, exact: (1) per case (= particle_id) and time T in {0, 1200, 2400, 3600} s the (kelp_status, failure_reason) pair of the
output file (SC1: (4, 0) at T = 0 and before the release) equals F-C; (2) the pair counts per T equal F-C's, so (3, 2) == 2 at the end and the user kernel saw
state 60 exactly 2 times (and state 51 as often as F-C's recorder), each in the failing step only; (3) the final codes and Parcels state equal F-C's.
Gated within the tolerance's abs (1e-6 m): h and v of every case after each of the 3 steps, finite (CR6). F-C stores positions only after the third
step, so the positions after steps 1 and 2 are taken from the F-E fixture (the KELP golden to which F-C's CPU build is identical, F-C self-check part5
"final_positions_vs_F_E": max h 0.0 m) in a second GPU run with one execute call per step. Reported (CR4): for the S3 case the GPU vs F-C separation of the
end point and the F-E fixture's recorded margins to the open edge (the k4 stage point is not observable through execute). A code flip is never exempted.
"""
import functools
import tempfile
from pathlib import Path

import numpy as np

import p2lib
import parcels
import parcels.gpu.device.interfaces as di
import parcels.kelp.run.interfaces as ri
import _gpulib as G

C_EXPECTED = 108
TIMES = [0.0, 1200.0, 2400.0, 3600.0]


def _pset(ec):
    rs = ec["release_step"]
    t_rel = np.where(rs >= 0, rs * G.DT, 0.0)
    pset = parcels.ParticleSet(fieldset=p2lib.shared_fieldset(), x=ec["lon"][:, 0].copy(), y=ec["lat"][:, 0].copy(),
                               z=ec["z"][:, 0].copy(), t=np.asarray(t_rel, np.float64).astype("timedelta64[s]"))
    return pset, t_rel


@functools.cache
def gpu_fe_run():
    """One execute of 3 steps with output file and recorder -> {"device", "rows", "t_release", "seen", "state"}; host data only."""
    ec = p2lib.edge_cases()
    pset, t_rel = _pset(ec)
    seen = []

    def Recorder(particles, fieldset):                                   # noqa: N802 (Parcels kernel naming)
        seen.append((len(seen), np.asarray(particles.particle_id).copy(), np.asarray(particles.state).copy()))

    with tempfile.TemporaryDirectory() as tmp, G.gpu_run_env(tmp, **p2lib.PARITY):
        device = G.device_name_of_run()
        out = Path(tmp) / "fe.parquet"
        pfile = parcels.ParticleFile(str(out), outputdt=G.DT, mode="w")
        pset.execute([ri.AdvectionRK4_3D_KELP, Recorder], dt=G.DT, runtime=3 * G.DT, output_file=pfile, verbose_progress=False)
        rows = G.read_rows(out)
        di.kelp_prefetch_stats(pset)                                     # the set ran on the GPU path
        state = G.state_by_id(pset, cols=("lon", "lat", "z", "kelp_status", "failure_reason", "state"))
    return {"device": device, "rows": rows, "t_release": t_rel, "seen": seen, "state": state}


@functools.cache
def gpu_fe_steps():
    """The same cases with one execute call per step -> {"device", "steps": [state by id after step 1, 2, 3]}."""
    ec = p2lib.edge_cases()
    pset, _ = _pset(ec)
    steps = []
    with tempfile.TemporaryDirectory() as tmp, G.gpu_run_env(tmp, **p2lib.PARITY):
        device = G.device_name_of_run()
        for _ in range(3):
            pset.execute([ri.AdvectionRK4_3D_KELP], dt=G.DT, runtime=G.DT, verbose_progress=False)
            steps.append(G.state_by_id(pset))
    return {"device": device, "steps": steps}


def _ref():
    return G.cref("edge/fe_execute.npz")


def code_flip_ids(st, fr, ref_st, ref_fr):
    """(id, T index, (got), (want)) of every pair that differs (CR4: reported with the id; no exemption)."""
    return [(int(i), int(k), (int(st[i, k]), int(fr[i, k])), (int(ref_st[i, k]), int(ref_fr[i, k])))
            for i, k in zip(*np.nonzero((st != ref_st) | (fr != ref_fr)))]


# ------------------------------------------------------------------------------------------------- (1) / (2)
def test_sc2_1_pair_per_case_and_time_equals_f_c():
    r, ref = gpu_fe_run(), _ref()
    assert r["device"] == "cuda"
    C = len(ref["case"])
    assert C == C_EXPECTED
    st, fr = G.pairs_by_time(r["rows"], C, r["t_release"], TIMES)
    assert (st >= 0).all(), "a (case, T) pair is missing from the output file (SC1)"
    assert (st[:, 0] == 4).all() and (fr[:, 0] == 0).all(), "SC1: every particle is (4, 0) at T = 0"
    flips = code_flip_ids(st, fr, ref["kelp_status"], ref["failure_reason"])
    assert not flips, f"{len(flips)} code flips (id, T index, GPU pair, F-C pair); first: {flips[:4]}"


def test_sc2_2_counts_per_pair_and_time_equal_f_c(record_property):
    r, ref = gpu_fe_run(), _ref()
    C = len(ref["case"])
    st, fr = G.pairs_by_time(r["rows"], C, r["t_release"], TIMES)
    got = G.pair_counts(st, fr)
    assert np.array_equal(got, ref["counts"]), f"counts differ at T index {np.nonzero((got != ref['counts']).any(axis=(1, 2)))[0].tolist()}"
    assert (got.sum(axis=(1, 2)) == C).all()
    assert int(got[3, 3, 2]) == 2, "the (3, 2) count at the end must be 2 (P3.G3.2b)"
    record_property("counts_final", {f"{s},{q}": int(got[3, s, q]) for s in range(5) for q in range(5) if got[3, s, q]})


def test_a_user_kernel_sees_state_51_and_60_in_the_failing_step_only(record_property):
    r, ref = gpu_fe_run(), _ref()
    per_id = {}
    for call, ids, states in r["seen"]:
        for p, s in zip(ids.tolist(), states.tolist()):
            per_id.setdefault(int(p), []).append((int(call), int(s)))
    want = {}
    for call, p, s in zip(ref["seen_call"].tolist(), ref["seen_particle_id"].tolist(), ref["seen_state"].tolist()):
        want.setdefault(int(p), []).append((int(call), int(s)))
    n60 = sum(1 for v in per_id.values() for _, s in v if s == 60)
    n51 = sum(1 for v in per_id.values() for _, s in v if s == 51)
    record_property("n_state_51", n51)
    record_property("n_state_60", n60)
    assert n60 == 2, f"the user kernel must see state 60 exactly 2 times, saw {n60}"
    assert n51 == int((ref["seen_state"] == 51).sum()) and n51 > 0
    bad = [p for p in want if per_id.get(p) != want[p]]
    assert not bad and set(per_id) == set(want), f"{len(bad)} cases: the recorder's view differs from F-C's, first ids {bad[:5]}"


def test_final_codes_and_state_equal_f_c_and_the_file_is_complete():
    r, ref = gpu_fe_run(), _ref()
    s = G.by_id(r["state"], ref["particle_id"])
    assert np.array_equal(s["kelp_status"], ref["final_kelp_status"]) and np.array_equal(s["failure_reason"], ref["final_failure_reason"])
    assert np.array_equal(s["state"], ref["state"]), "Parcels state after the call differs from F-C"
    n_s10 = int((r["t_release"] > 0).sum())
    C = len(ref["case"])
    assert len(r["rows"]["t"]) == (C - n_s10) * 2 + C * 2, "rows of the output file (as F-C's rows_count check)"


# ------------------------------------------------------------------------------------------------- (3) h, v after each step
def test_h_and_v_after_each_of_the_three_steps_are_within_abs(record_property):
    r, ref, ec = gpu_fe_steps(), _ref(), p2lib.edge_cases()
    assert r["device"] == "cuda"
    abs_ = float(G.tol("edge_codes")["abs"])
    fails = []
    for n, st in enumerate(r["steps"], start=1):
        s = G.by_id(st, ref["particle_id"])
        assert not G.nonfinite_problems(s["lon"], s["lat"], s["z"]), "CR6: every F-E position must be finite"
        # codes after each step equal the F-E fixture's (== F-C's, F-C self-check part5)
        flips = G.code_mismatches(s["kelp_status"], s["failure_reason"], ec["status"][:, n], ec["failure_reason"][:, n])
        if n == 3:
            lon_r, lat_r, z_r = ref["lon"], ref["lat"], ref["z"]                 # F-C: positions after the third step
        else:
            lon_r, lat_r, z_r = ec["lon"][:, n], ec["lat"][:, n], ec["z"][:, n]   # F-E (KELP): F-C stores no intermediate positions
        h, v = p2lib.separation(s["lon"], s["lat"], s["z"], lon_r, lat_r, z_r)
        record_property(f"step{n}.max_h_m", float(h.max()))
        record_property(f"step{n}.max_v_m", float(v.max()))
        record_property(f"step{n}.n_compared", int(len(h)))
        record_property(f"step{n}.n_bit_identical", G.n_bit_identical(s["lon"], s["lat"], s["z"], lon_r, lat_r, z_r))
        if h.max() > abs_ or v.max() > abs_:
            fails.append(f"step {n}: max h {h.max():.3g} m, max v {v.max():.3g} m")
        if flips.any():
            fails.append(f"step {n}: {int(flips.sum())} code flips (ids {np.nonzero(flips)[0][:5].tolist()})")
        assert len(h) == C_EXPECTED
    assert not fails, "; ".join(fails)


def test_s3_case_report_fields_are_present(record_property):
    """CR4 reported: the S3 case's GPU vs F-C end-point separation and the F-E fixture's recorded margins to the open edge."""
    r, ref, ec = gpu_fe_run(), _ref(), p2lib.edge_cases()
    s = G.by_id(r["state"], ref["particle_id"])
    s3 = [i for i in range(len(ec["row"])) if str(ec["row"][i]) == "S3"]
    assert len(s3) == 1, "the F-E fixture holds exactly one S3 case"
    i = s3[0]
    h, v = p2lib.separation(s["lon"][i:i + 1], s["lat"][i:i + 1], s["z"][i:i + 1], ref["lon"][i:i + 1], ref["lat"][i:i + 1], ref["z"][i:i + 1])
    record_property("s3.end_point_h_m", float(h[0]))
    record_property("s3.end_point_v_m", float(v[0]))
    info = ec["info"]["cases"][str(ec["case"][i])]
    record_property("s3.fixture_margins", {k: v for k, v in info.items() if "margin" in k or "dist" in k})
    assert (int(s["kelp_status"][i]), int(s["failure_reason"][i])) == (int(ref["final_kelp_status"][i]), int(ref["final_failure_reason"][i]))


# ------------------------------------------------------------------------------------------------- test of the test
def test_a_planted_code_change_in_the_gpu_result_fails_the_comparison_naming_the_id():
    """CR4 test idea: a planted code change at one id in a scratch copy of the GPU result fails the comparison naming the id."""
    r, ref = gpu_fe_run(), _ref()
    C = len(ref["case"])
    st, fr = G.pairs_by_time(r["rows"], C, r["t_release"], TIMES)
    assert not code_flip_ids(st, fr, ref["kelp_status"], ref["failure_reason"]), "the unplanted GPU result must agree with F-C"
    st = st.copy()
    st[17, 3] = 3 if st[17, 3] != 3 else 1
    flips = code_flip_ids(st, fr, ref["kelp_status"], ref["failure_reason"])
    assert len(flips) == 1 and flips[0][0] == 17 and flips[0][1] == 3, flips
