"""G4.1 day10 (tolerances.yaml P4.G4.1 day10; MERGE_SPEC v1.58 CR2-CR4, CR6, CR8, v1.20 item 1).

The W10 10k golden release set (~/data/golden/p0/kelp/w10_10k: 9000 main at 300 m, 500 edge_surface, 500 edge_bottom) goes through the Parcels
front end on the GPU build: ParticleSet(fieldset, x, y, z) and `ParticleSet.execute(AdvectionRK4_3D_KELP, dt = 1200 s)` in 60 segments of 14400 s with
PARCELS_KELP_DEVICE = "cuda" and the default run config (continuity + fixw, TF37; F-C2); after each segment the float64 state is read with `kelp_state`
(the GPU path downloads at the execute return, HD2 (vi)) and matched BY TIME VALUE and per particle_id with the frozen CPU run F-C2 traj/w10_10k.npz (p5x/cpu_ref_fixw)
(the fork CPU build at tag gate-P3; no CPU run in this suite, CR7). Rows 1..60 of F-C2 are compared (row 0 is the release state before the first
execute, which `kelp_state` cannot read on a set that has not run).
Gated: main set at t = 864000 s (day 10): median / p95 / max of h and v within the tolerance's thresholds (v1.20 item 1: p95 <= 1 m is the plan's
"about 1 m after 10 days"); kelp_status / failure_reason identical at EVERY matched time for the main set and both edge sets (R-009, no exemption);
every reference id present at every time (CR2); 10 000 points per time, every position finite (CR6). Reported: day 1 and every matched time (median,
p95, max, count of bit-identical particles), the edge sets' separations, the Parcels `state` agreement.
"""
import functools
import tempfile

import numpy as np
import pytest

import p0lib
import p2lib
import parcels.gpu.device.interfaces as di
import parcels.kelp.run.interfaces as ri
import _gpulib as G

DAY10_S = 864000.0
DAY1_S = 86400.0


@functools.cache
def gpu_run():
    """The 60-segment GPU run -> {"device", "times", "states": {seg: columns by particle_id}, "loads"}; host data only."""
    rel = p2lib.release_set()
    pset = p2lib.make_pset(p2lib.shared_fieldset(), rel[:, 0], rel[:, 1], rel[:, 2])
    states = {}
    with tempfile.TemporaryDirectory() as tmp, G.gpu_run_env(tmp):
        device = G.device_name_of_run()
        for seg in range(1, G.N_SEG + 1):
            pset.execute([ri.AdvectionRK4_3D_KELP], dt=G.DT, runtime=G.SEGMENT_S, verbose_progress=False)
            states[seg] = G.state_by_id(pset)
        stats = di.kelp_prefetch_stats(pset)
    return {"device": device, "states": states, "loads": tuple(stats.loads), "times": [seg * G.SEGMENT_S for seg in states]}


def _ref():
    return G.cref2("traj/w10_10k.npz")                                      # F-C2 (TF9, TF37)


def _at(seg):
    """(GPU state, reference columns of the same time and particle order) for segment seg (time matched by value, T6)."""
    run, ref = gpu_run(), _ref()
    t = float(seg) * G.SEGMENT_S
    k = np.nonzero(ref["time"] == t)[0]
    assert len(k) == 1, f"no reference time at t = {t} s"
    k = int(k[0])
    g = run["states"][seg]
    ids = ref["particle_id"][k]
    gi = G.by_id(g, ids)
    return gi, {c: ref[c][k] for c in ("lon", "lat", "z", "kelp_status", "failure_reason", "state")}, ids


def test_the_run_used_the_gpu_path_and_the_matched_times_are_the_reference_times():
    run, ref = gpu_run(), _ref()
    assert run["device"] == "cuda"
    assert len(run["states"]) == G.N_SEG
    assert run["times"] == [float(t) for t in ref["time"][1:]], "segment end times must equal the reference's output times by value (T6)"
    assert len(run["loads"]) > 0, "the GPU run must have loaded records onto the device (PrefetchStats.loads)"


def test_cr2_every_reference_id_is_present_at_every_compared_time():
    run, ref = gpu_run(), _ref()
    bad = {}
    for seg in range(1, G.N_SEG + 1):
        probs = G.match_problems(run["states"][seg]["particle_id"], ref["particle_id"][seg])
        if probs:
            bad[seg] = probs
    assert not bad, bad


@pytest.mark.parametrize("day,t", [(1, DAY1_S), (10, DAY10_S)], ids=["day1", "day10"])
def test_main_set_separation_at_day_1_reported_and_day_10_gated(day, t, record_property):
    seg = int(t / G.SEGMENT_S)
    g, r, ids = _at(seg)
    h, v = p2lib.separation(g["lon"], g["lat"], g["z"], r["lon"], r["lat"], r["z"])
    m = p2lib.subset_masks()["main"]
    s = G.stats_hv(h[m], v[m])
    for q in ("h", "v"):
        for stat in ("median", "p95", "max"):
            record_property(f"main.day{day}.{q}.{stat}", s[q][stat])
    record_property(f"main.day{day}.n", int(m.sum()))
    record_property(f"main.day{day}.n_bit_identical", G.n_bit_identical(g["lon"][m], g["lat"][m], g["z"][m], r["lon"][m], r["lat"][m],
                                                                        r["z"][m]))
    assert int(m.sum()) == 9000
    if day == 10:
        assert not G.threshold_problems(s, G.thresholds("day10")), G.threshold_problems(s, G.thresholds("day10"))


@pytest.mark.parametrize("subset", ["main", "edge_surface", "edge_bottom"])
def test_codes_identical_at_every_matched_time(subset, record_property):
    m = p2lib.subset_masks()[subset]
    bad = {}
    for seg in range(1, G.N_SEG + 1):
        g, r, ids = _at(seg)
        n = int(G.code_mismatches(g["kelp_status"], g["failure_reason"], r["kelp_status"], r["failure_reason"])[m].sum())
        if n:
            bad[int(seg * G.SEGMENT_S)] = n
    record_property(f"{subset}.n_times_with_code_mismatch", len(bad))
    assert not bad, f"{subset}: code mismatches (time -> count): {dict(list(bad.items())[:5])}"


def test_cr6_every_compared_point_is_counted_and_finite(record_property):
    n_points = 0
    for seg in range(1, G.N_SEG + 1):
        g, r, ids = _at(seg)
        assert not G.nonfinite_problems(g["lon"], g["lat"], g["z"]), f"non-finite position at t = {seg * G.SEGMENT_S:.0f} s"
        assert not G.nonfinite_problems(r["lon"], r["lat"], r["z"])
        n_points += len(ids)
    record_property("n_compared_points", n_points)
    assert n_points == G.N_SEG * p2lib.N_PART


def test_all_matched_times_are_reported(record_property):
    m = p2lib.subset_masks()["main"]
    for seg in range(1, G.N_SEG + 1):
        g, r, _ = _at(seg)
        h, v = p2lib.separation(g["lon"], g["lat"], g["z"], r["lon"], r["lat"], r["z"])
        for q, arr in (("h", h[m]), ("v", v[m])):
            s = p0lib.stats(arr)
            record_property(f"main.t{int(seg * G.SEGMENT_S)}.{q}", {k: s[k] for k in ("median", "p95", "max")})
        record_property(f"main.t{int(seg * G.SEGMENT_S)}.n_bit_identical",
                        G.n_bit_identical(g["lon"][m], g["lat"][m], g["z"][m], r["lon"][m], r["lat"][m], r["z"][m]))
        record_property(f"t{int(seg * G.SEGMENT_S)}.n_state_differs", int((g["state"] != r["state"]).sum()))


@pytest.mark.parametrize("subset", ["edge_surface", "edge_bottom"])
def test_edge_set_separation_is_reported_not_gated(subset, record_property):
    m = p2lib.subset_masks()[subset]
    for seg in (6, 60):                                                       # day 1 and day 10
        g, r, _ = _at(seg)
        h, v = p2lib.separation(g["lon"], g["lat"], g["z"], r["lon"], r["lat"], r["z"])
        for q, arr in (("h", h[m]), ("v", v[m])):
            s = p0lib.stats(arr)
            for stat in ("median", "p95", "max"):
                record_property(f"{subset}.t{int(seg * G.SEGMENT_S)}.{q}.{stat}", s[stat])
    assert int(m.sum()) == 500
