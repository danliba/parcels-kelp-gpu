"""G4.1 per_step (tolerances.yaml P4.G4.1 per_step; MERGE_SPEC v1.47 DM2, v1.48 FK1-FK3, v1.58 CR2-CR6, CR8).

One RK4 step (dt 1200 s, continuity + residual W) of the GPU parity API `parcels.gpu.cuda.interfaces.kelp_rk4_step` from the 11 F-P
starting states of ~/data/golden/p2/kelp_step (t = 0, 24 h, ..., 240 h; every start lies on a snapshot), with the RecordVelocity built
from Phase 1 functions in the test (the input builder of P2.G2.1 per_step's note, CR7) and the GPU step mesh (GPU `build_step_mesh`).
Reference: F-C cpu_ref/per_step/h<hour>.npz (fork CPU build at tag gate-P3), matched per particle_id (the slot index of the F-P arrays;
CR2). Gated per subset [main, edge_surface, edge_bottom]: max of h and v <= the tolerance's abs, codes (kelp_status, failure_reason)
exact (R-009: no exemption), the number of compared points equal to the expected 10 000 and every position finite (CR6: no NaN in the F-P
states). Reported: median, p95 of h and v, the count of bit-identical particles, the first-stage u, v, w differences to F-C.
Also: FK3 a particle in a zero field is unchanged bit for bit; FK1 / DS5 no result depends on the order of the arrays; ST7 the elem
hint is not read; CR2 matching rules and CR6 NaN handling on planted results.
"""
import numpy as np
import pytest

import p0lib
import p2lib
import parcels.gpu.cuda.interfaces as ci
import _gpulib as G

IDS = [f"h{h:03d}" for h in G.HOURS]
N = p2lib.N_PART


def _step(hour, perm=None, elem=None, vel=None, vel_next="payload", status=None, reason=None):
    """kelp_rk4_step (GPU) from F-P start `hour`; perm reorders the particle arrays (FK1 / DS5)."""
    s, v0, vn, dtn = G.step_inputs(hour)
    gm = G.gpu_step_mesh()
    ix = np.arange(N) if perm is None else perm
    lon, lat, z, st, fr, el = p2lib.step_args(s["lon"][ix], s["lat"][ix], s["z"][ix],
                                              (s["status"] if status is None else status)[ix],
                                              (s["failure_reason"] if reason is None else reason)[ix],
                                              s["elem0"][ix] if elem is None else np.full(N, elem))
    out = ci.kelp_rk4_step(lon, lat, z, st, fr, el, gm, v0 if vel is None else vel, vn if vel_next == "payload" else vel_next,
                           dtn, float(s["dt"]), float(s["time_dir"]))
    return s, {"lon": lon, "lat": lat, "z": z, "kelp_status": st, "failure_reason": fr, "elem": el, "u": out[0], "v": out[1],
               "w": out[2], "particle_id": ix.astype(np.int64)}, out


@pytest.mark.parametrize("hour", G.HOURS, ids=IDS)
def test_one_step_equals_f_c_per_step(hour, record_property):
    ref = G.cref(f"per_step/h{hour:03d}.npz")
    s, r, out = _step(hour, elem=None)
    assert all(a.dtype == np.float64 and a.shape == (N,) for a in out), "diagnostics (u, v, w) must be (P,) float64"
    assert not G.match_problems(r["particle_id"], ref["particle_id"])
    assert np.isfinite(r["lon"]).all() and np.isfinite(r["lat"]).all() and np.isfinite(r["z"]).all(), "CR6: no NaN expected"
    h, v = p2lib.separation(r["lon"], r["lat"], r["z"], ref["lon"], ref["lat"], ref["z"])
    code_bad = G.code_mismatches(r["kelp_status"], r["failure_reason"], ref["kelp_status"], ref["failure_reason"])
    record_property("n_compared", int(len(h)))
    record_property("n_bit_identical", G.n_bit_identical(r["lon"], r["lat"], r["z"], ref["lon"], ref["lat"], ref["z"]))
    record_property("n_code_mismatch", int(code_bad.sum()))
    for name, a, b in (("u", r["u"], ref["u"]), ("v", r["v"], ref["v"]), ("w", r["w"], ref["w"])):
        record_property(f"diag_{name}_max_abs_diff", float(np.max(np.abs(a - b))))
    abs_ = float(G.tol("per_step")["abs"])
    fails = []
    for name, m in p2lib.subset_masks().items():
        for q, arr in (("h", h[m]), ("v", v[m])):
            for stat, val in p0lib.stats(arr).items():
                record_property(f"{name}.{q}.{stat}", val)
        record_property(f"{name}.n_bit_identical", G.n_bit_identical(r["lon"][m], r["lat"][m], r["z"][m], ref["lon"][m], ref["lat"][m],
                                                                    ref["z"][m]))
        if h[m].max() > abs_ or v[m].max() > abs_:
            fails.append(f"{name}: max h {h[m].max():.3g} m, max v {v[m].max():.3g} m")
        if code_bad[m].any():
            fails.append(f"{name}: {int(code_bad[m].sum())} code mismatches (ids {np.nonzero(code_bad & m)[0][:5].tolist()})")
    assert len(h) == N
    assert not fails, "; ".join(fails)


@pytest.mark.parametrize("hour", [0, 120, 240], ids=["h000", "h120", "h240"])
def test_elem_hint_does_not_change_the_result(hour):
    """ST7: the same step with every elem hint reset to -1 is bit-identical to the step with KELP's start elements (the hint is
    never read; elem is written only for R31)."""
    _, a, _ = _step(hour)
    _, b, _ = _step(hour, elem=-1)
    for k in ("lon", "lat", "z", "kelp_status", "failure_reason", "u", "v", "w"):
        assert G.same_bits(a[k], b[k]), f"{k} depends on the elem hint"


@pytest.mark.parametrize("hour", [0, 72, 240], ids=["h000", "h072", "h240"])
def test_fk3_zero_field_leaves_every_particle_unchanged(hour):
    """FK3 test idea: U = V = W = 0 everywhere: lon, lat, z bitwise unchanged (the RK4 sum starts from +0.0, so d = +0.0 in every
    component), codes unchanged, diagnostics +0.0."""
    s, v0, _, _ = G.step_inputs(hour)
    zero = type(v0)(v0.record, np.zeros_like(v0.u), np.zeros_like(v0.v), np.zeros_like(v0.w))
    _, r, out = _step(hour, vel=zero, vel_next=None)
    alive = s["status"] == 1
    for k, src in (("lon", "lon"), ("lat", "lat"), ("z", "z")):
        assert G.same_bits(r[k][alive], s[src][alive]), f"{k} moved in a zero field"
    assert np.array_equal(r["kelp_status"], s["status"].astype(np.int8)), "codes changed in a zero field"
    assert np.array_equal(r["failure_reason"], s["failure_reason"].astype(np.int8))
    for a in out:
        assert (a[alive] == 0.0).all(), "diagnostics must be 0.0 in a zero field"


@pytest.mark.parametrize("hour", [0, 120, 240], ids=["h000", "h120", "h240"])
def test_fk2_the_parity_api_evaluates_only_alive_slots(hour):
    """FK2 on the parity API (the CPU's evaluation rule: kelp_status == ALIVE only): NOT_RELEASED (4), OUTSIDE (3) and BEACHED (2) slots keep lon, lat, z and both
    codes bit for bit, their diagnostics are 0.0, and the ALIVE slots equal F-C per_step within the per_step abs (no neighbour effect)."""
    s = p2lib.start_state(hour)
    ref = G.cref(f"per_step/h{hour:03d}.npz")
    status = s["status"].copy()
    reason = s["failure_reason"].copy()
    status[0:10], status[10:20], status[20:30] = 4, 3, 2
    reason[0:10], reason[10:20], reason[20:30] = 0, 1, 0
    _, r, (u, v, w) = _step(hour, status=status, reason=reason)
    frozen = np.zeros(N, bool)
    frozen[:30] = True
    for k, src in (("lon", "lon"), ("lat", "lat"), ("z", "z")):
        assert G.same_bits(r[k][frozen], s[src][frozen]), f"{k} of a non-evaluated slot changed"
    assert np.array_equal(r["kelp_status"][frozen], status[frozen].astype(np.int8)) and np.array_equal(r["failure_reason"][frozen], reason[frozen])
    assert (u[frozen] == 0.0).all() and (v[frozen] == 0.0).all() and (w[frozen] == 0.0).all()
    alive = ~frozen
    h, vv = p2lib.separation(r["lon"][alive], r["lat"][alive], r["z"][alive], ref["lon"][alive], ref["lat"][alive], ref["z"][alive])
    abs_ = float(G.tol("per_step")["abs"])
    assert h.max() <= abs_ and vv.max() <= abs_, "evaluated slots changed by their non-evaluated neighbours"


@pytest.mark.parametrize("hour", [24, 168], ids=["h024", "h168"])
def test_fk1_ds5_reversed_array_order_gives_the_same_values_per_particle_id(hour):
    """FK1 / DS5 (M5): one thread per particle, no cross-thread arithmetic: the same step with the arrays in reversed order gives
    the same lon, lat, z, codes and diagnostics per particle_id, bit for bit."""
    _, a, _ = _step(hour)
    _, b, _ = _step(hour, perm=np.arange(N)[::-1].copy())
    ba = G.by_id(b, np.arange(N))
    for k in ("lon", "lat", "z", "kelp_status", "failure_reason", "u", "v", "w"):
        assert G.same_bits(a[k], ba[k]), f"{k} depends on the order of the particles"


# ------------------------------------------------------------------------------------------------- CR2 / CR6
def test_cr2_a_result_with_one_id_removed_fails_naming_it_and_a_permuted_one_passes():
    """CR2 on a real GPU result (F-P start_h000 after one step): the matching by particle_id reports a removed id by name, an extra id, and passes a
    permuted order (values follow the ids)."""
    ref = G.cref("per_step/h000.npz")
    _, r, _ = _step(0)
    ids = r["particle_id"]
    assert not G.match_problems(ids, ref["particle_id"])
    probs = G.match_problems(np.delete(ids, 1234), ref["particle_id"])
    assert probs and "1234" in probs[0], probs
    assert G.match_problems(np.append(ids, 99999), ref["particle_id"]), "an extra id must fail"
    perm = np.random.default_rng(1).permutation(len(ids))
    state = {k: v[perm] for k, v in r.items() if k in ("particle_id", "lon", "lat", "z", "kelp_status", "failure_reason")}
    back = G.by_id(state, ref["particle_id"])
    assert not G.match_problems(state["particle_id"], ref["particle_id"])
    assert G.same_bits(back["lon"], r["lon"]) and G.same_bits(back["z"], r["z"]), "by_id must undo a permutation"


def test_cr6_a_nan_planted_at_a_finite_reference_position_fails_and_an_r31_start_passes():
    s, v0, vn, dtn = G.step_inputs(0)
    gm = G.gpu_step_mesh()
    lon, lat, z, st, fr, el = p2lib.step_args(s["lon"][:200], s["lat"][:200], s["z"][:200], s["status"][:200], s["failure_reason"][:200],
                                              s["elem0"][:200])
    lat_in = lat.copy()
    lat[5] = np.nan                                                         # R31 start state (v1.35)
    ci.kelp_rk4_step(lon, lat, z, st, fr, el, gm, v0, vn, dtn, float(s["dt"]), float(s["time_dir"]))
    assert (int(st[5]), int(fr[5]), int(el[5])) == (3, 1, -1), "R31: OUTSIDE / INTERPOLATION_FAILED, elem -1"
    assert np.isnan(lat[5]) and G.same_bits(lat[5:6], np.array([np.nan])), "the NaN pattern must be kept bit for bit"
    assert not G.nonfinite_problems(lon, lat, z, allowed_nonfinite=np.arange(200) == 5), "an R31 id with equal patterns passes"
    assert G.nonfinite_problems(lon, lat, z), "without the R31 allowance the non-finite position must be reported"
    planted = lon.copy()
    planted[7] = np.nan
    assert G.nonfinite_problems(planted, lat_in, z, allowed_nonfinite=np.arange(200) == 5), "a planted NaN must fail"
