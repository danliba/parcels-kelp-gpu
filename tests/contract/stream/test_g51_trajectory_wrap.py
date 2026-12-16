"""G5.1 trajectory_wrap and depth_identity (tolerances.yaml P5.G5.1 trajectory_wrap, depth_identity; MERGE_SPEC v1.70 RW3, RW4, v1.78 F-W (1), v1.58 CR2-CR6).

The p0 golden release set (10k: 9000 main at 300 m, 500 edge_surface, 500 edge_bottom) released at t = 2,419,200 s (day 28) and run on the GPU build in cycle mode on M31 to
t = 2,937,600 s (day 34, 432 steps), outputs every 14,400 s (Parquet), continuity + fixw (default helper), as fixture F-W2 (1) was produced by the CPU build at tag gate-P4
(F-W2, ~/data/golden/p5x/cpu_wrap_fixw/cycle_day28_to_34: traj.parquet and final_state.npz; READ, never regenerated). Per particle_id, by time VALUE (CR2):
  * codes (kelp_status, failure_reason) exact at every output time for every id of every set (CR4, no exemption; from the Parquet rows) and in the final float64 state;
  * main set, final float64 state at t = 2,937,600 s: median / p95 / max of the horizontal and the vertical separation within the thresholds of
    tolerances.yaml P5.G5.1.trajectory_wrap (copied from P4.G4.1 day10; the copy is checked against P4.G4.1 day10); every output time reported (from the stored float32
    positions, so quantised to about 1 m; reported, not gated); the edge sets' separations reported;
  * every position of the final main-set state finite (CR6).
RW4 / depth_identity: the same run at ring depth 3 (plan monkeypatched as RR4) equals the depth-4 run bit for bit: lon, lat, z (the stored Parquet values at every output
time and the final float64 state) and the codes, per particle_id (abs 0, rel 0).
The tests of the test: one id's code changed in a copy of the result is reported naming it; one value moved by one ulp is reported by the depth comparison.
"""
import numpy as np
import pytest

import p0lib
import p2lib
import _gpulib as G
import _streamlib as S

CASE = "cycle"
SUBSETS = ("main", "edge_surface", "edge_bottom")


def _times():
    return S.fw(CASE)["order"]["parquet_times_s"]


def _rows(depth):
    return S.rows_by_time(S.m31_run(CASE, depth)["rows"], p2lib.N_PART, _times())


def _ref_rows():
    return S.rows_by_time(S.fw(CASE)["rows"], p2lib.N_PART, _times())


def test_the_tolerance_entries_are_the_copies_of_p4_g4_1_day10_and_depth_identity_is_exact():
    e = S.tol("P5", "G5.1", "trajectory_wrap")
    assert e["thresholds"] == G.thresholds("day10"), "P5.G5.1 trajectory_wrap's thresholds must be the numbers of P4.G4.1 day10 (copied, CV12)"
    assert e["rel"] == 0.0 and e["subsets"] == ["main"]
    assert not S.exact_entry_problems(S.tol("P5", "G5.1", "depth_identity")), S.exact_entry_problems(S.tol("P5", "G5.1", "depth_identity"))


def test_rw3_the_gpu_run_took_the_432_steps_and_wrote_f_w_s_output_times_for_every_particle(record_property):
    run = S.m31_run(CASE, 4)
    o = S.fw(CASE)["order"]
    assert run["device"] == "cuda" and run["plan_depth"] == 4
    assert run["steps"] == o["steps"] and run["t_end"] == o["t_start_s"] + o["runtime_s"]
    g, r = _rows(4), _ref_rows()
    record_property("n_rows_gpu", g["n_rows"])
    record_property("n_rows_f_w", r["n_rows"])
    assert g["n_unmatched"] == 0 and g["present"].all(), "every id must have a row at every F-W output time and no other time may be written"
    assert g["n_rows"] == r["n_rows"] == len(_times()) * p2lib.N_PART
    assert r["present"].all()


@pytest.mark.parametrize("subset", SUBSETS)
def test_rw3_codes_identical_to_f_w_at_every_output_time(subset, record_property):
    m = p2lib.subset_masks()[subset]
    g, r = _rows(4), _ref_rows()
    gs = {k: (v[:, m] if isinstance(v, np.ndarray) else v) for k, v in g.items()}
    rs = {k: (v[:, m] if isinstance(v, np.ndarray) else v) for k, v in r.items()}
    probs = S.code_problems(gs, rs, _times())
    record_property(f"{subset}.n_ids", int(m.sum()))
    assert not probs, probs


def test_rw3_final_state_codes_identical_to_f_w_for_every_set():
    run, ref = S.m31_run(CASE, 4), S.fw(CASE)["final"]
    assert not G.match_problems(run["final"]["particle_id"], ref["particle_id"])
    g = G.by_id(run["final"], ref["particle_id"])
    bad = G.code_mismatches(g["kelp_status"], g["failure_reason"], ref["kelp_status"], ref["failure_reason"])
    ids = ref["particle_id"][bad][:5].tolist()
    assert not bad.any(), f"{int(bad.sum())} ids with different codes at t = 2,937,600 s, e.g. particle_id {ids}"


def test_rw3_main_set_separation_at_day_34_is_within_the_p4_g4_1_day10_thresholds(record_property):
    run, ref = S.m31_run(CASE, 4), S.fw(CASE)["final"]
    g = G.by_id(run["final"], ref["particle_id"])
    h, v = p2lib.separation(g["lon"], g["lat"], g["z"], ref["lon"], ref["lat"], ref["z"])
    m = p2lib.subset_masks()["main"]
    assert int(m.sum()) == 9000
    assert not G.nonfinite_problems(g["lon"][m], g["lat"][m], g["z"][m]), "CR6: every main-set position must be finite"
    s = G.stats_hv(h[m], v[m])
    for q in ("h", "v"):
        for stat in ("median", "p95", "max"):
            record_property(f"main.day34.{q}.{stat}", s[q][stat])
    record_property("main.day34.n_bit_identical", G.n_bit_identical(g["lon"][m], g["lat"][m], g["z"][m], ref["lon"][m], ref["lat"][m], ref["z"][m]))
    thr = S.tol("P5", "G5.1", "trajectory_wrap")["thresholds"]
    assert not G.threshold_problems(s, thr), G.threshold_problems(s, thr)


def test_rw3_every_output_time_is_reported_main_set_from_the_stored_positions(record_property):
    g, r = _rows(4), _ref_rows()
    m = p2lib.subset_masks()["main"]
    times = _times()
    for ti, t in enumerate(times):
        h, v = p2lib.separation(g["x"][ti][m], g["y"][ti][m], g["z"][ti][m], r["x"][ti][m], r["y"][ti][m], r["z"][ti][m])
        for q, arr in (("h", h), ("v", v)):
            s = p0lib.stats(arr)
            record_property(f"main.t{int(t)}.{q}", {k: s[k] for k in ("median", "p95", "max")})
    assert len(times) == 37


@pytest.mark.parametrize("subset", ["edge_surface", "edge_bottom"])
def test_rw3_edge_set_separations_are_reported_not_gated(subset, record_property):
    run, ref = S.m31_run(CASE, 4), S.fw(CASE)["final"]
    g = G.by_id(run["final"], ref["particle_id"])
    m = p2lib.subset_masks()[subset]
    h, v = p2lib.separation(g["lon"], g["lat"], g["z"], ref["lon"], ref["lat"], ref["z"])
    for q, arr in (("h", h[m]), ("v", v[m])):
        s = p0lib.stats(arr)
        for stat in ("median", "p95", "max"):
            record_property(f"{subset}.day34.{q}.{stat}", s[stat])
    assert int(m.sum()) == 500


def test_rw3_the_code_comparison_reports_one_id_whose_code_was_changed_naming_it():
    r = _ref_rows()
    planted = {k: (np.array(v) if isinstance(v, np.ndarray) else v) for k, v in r.items()}
    planted["status"][20, 4321] = 2
    probs = S.code_problems(planted, r, _times())
    assert len(probs) == 1 and "4321" in probs[0] and str(float(_times()[20])) in probs[0], probs
    assert not S.code_problems(r, r, _times())
    missing = {k: (np.array(v) if isinstance(v, np.ndarray) else v) for k, v in r.items()}
    missing["present"][3, 5] = False
    assert S.code_problems(missing, r, _times()), "a missing row must be reported"


# ------------------------------------------------------------------------------------------------------------- RW4 / depth_identity
def test_rw4_the_run_at_ring_depth_3_equals_depth_4_lon_lat_z_and_codes_at_every_output_time(record_property):
    a, b = S.m31_run(CASE, 4), S.m31_run(CASE, 3)
    assert a["plan_depth"] == 4 and b["plan_depth"] == 3
    probs = S.identical_rows_problems(_rows(3), _rows(4), _times())
    assert not probs, probs


def test_rw4_the_final_float64_state_at_depth_3_equals_depth_4_bit_for_bit():
    a, b = S.m31_run(CASE, 4), S.m31_run(CASE, 3)
    probs = S.final_state_problems(a["final"], b["final"])
    assert not probs, probs


def test_rw4_the_depth_comparison_reports_one_value_moved_by_one_ulp():
    a = _rows(4)
    planted = {k: (np.array(v) if isinstance(v, np.ndarray) else v) for k, v in a.items()}
    planted["x"] = S.plant_ulp(planted["x"], 7, 99)
    probs = S.identical_rows_problems(planted, a, _times())
    assert len(probs) == 1 and probs[0].startswith("x at t = ") and "99" in probs[0], probs
