"""G2.1 per_step (tolerances.yaml P2.G2.1 per_step; MERGE_SPEC v1.24 K5 (3), v1.12, v1.13 ST7, v1.16 T2, v1.28 F-P).
Gated: max of h and v <= 1e-6 m over each subset [main, edge_surface, edge_bottom], codes (kelp_status, failure_reason)
exact; median, p95 and the count of bit-identical particles are reported.

One RK4 step (dt 1200 s, continuity + residual W) of kelp_rk4_step from the same float64 states as KELP, for each of the 11
starting states t = 0, 24 h, ..., 240 h of ~/data/golden/p2/kelp_step, with RecordVelocity built from the Phase 1 functions
in the test (record_velocity) for the fixture's idx_vel / idx_vel_next and its dt_to_next. Every start lies on a snapshot, so
vel is the record idx_vel itself and vel_next the record idx_vel_next (the 240 h state: collapsed, vel_next None).
Also: elem hints reset to -1 give the same result bit for bit (ST7); slots KELP does not evaluate are unchanged bit for bit
(v1.12 S4, S10); the dtype / dt refusals of the kelp_rk4_step docstring.
"""
import numpy as np
import pytest

import p0lib
import p2lib
import parcels.gpu.step.interfaces as si

IDS = [f"h{h:03d}" for h in p2lib.HOURS]


def _payload(s):
    """(vel, vel_next, dt_to_next) of a start state; every F-P start is on a snapshot (alpha = 0)."""
    vel = p2lib.record_velocity(int(s["idx_vel"]))
    nxt = int(s["idx_vel_next"])
    return vel, (None if nxt < 0 else p2lib.record_velocity(nxt)), float(s["dt_to_next"])


def _step(s, mesh, elem=None, status=None, reason=None):
    lon, lat, z, st, fr, el = p2lib.step_args(s["lon"], s["lat"], s["z"], s["status"] if status is None else status,
                                              s["failure_reason"] if reason is None else reason, elem)
    vel, vel_next, dtn = _payload(s)
    out = si.kelp_rk4_step(lon, lat, z, st, fr, el, mesh, vel, vel_next, dtn, float(s["dt"]), float(s["time_dir"]))
    return (lon, lat, z, st, fr, el), out


@pytest.mark.parametrize("hour", p2lib.HOURS, ids=IDS)
def test_one_step_equals_kelp(hour, record_property):
    s = p2lib.start_state(hour)
    mesh = p2lib.step_mesh()
    (lon, lat, z, st, fr, _), out = _step(s, mesh, elem=s["elem0"])
    assert all(a.dtype == np.float64 and a.shape == (p2lib.N_PART,) for a in out), "diagnostics (u, v, w) must be (P,) float64"
    h, v = p2lib.separation(lon, lat, z, s["out_lon"], s["out_lat"], s["out_z"])
    assert np.isfinite(lon).all() and np.isfinite(lat).all() and np.isfinite(z).all()
    code_bad = (st != s["out_status"]) | (fr != s["out_failure_reason"])
    exact = (p2lib.bits(lon) == p2lib.bits(s["out_lon"])) & (p2lib.bits(lat) == p2lib.bits(s["out_lat"])) & (
        p2lib.bits(z) == p2lib.bits(s["out_z"]))
    record_property("n_particles", int(len(lon)))
    record_property("n_bit_identical", int(exact.sum()))
    record_property("n_code_mismatch", int(code_bad.sum()))
    fails = []
    for name, m in p2lib.subset_masks().items():
        hs, vs = h[m], v[m]
        for q, val in p0lib.stats(hs).items():
            record_property(f"{name}.h.{q}", val)
        for q, val in p0lib.stats(vs).items():
            record_property(f"{name}.v.{q}", val)
        record_property(f"{name}.n_bit_identical", int(exact[m].sum()))
        record_property(f"{name}.n", int(m.sum()))
        if hs.max() > p2lib.ABS_STEP or vs.max() > p2lib.ABS_STEP:
            fails.append(f"{name}: max h {hs.max():.3g} m, max v {vs.max():.3g} m")
        if code_bad[m].any():
            fails.append(f"{name}: {int(code_bad[m].sum())} code mismatches")
    assert not fails, "; ".join(fails)


@pytest.mark.parametrize("hour", p2lib.HOURS, ids=IDS)
def test_elem_hint_does_not_change_the_result(hour):
    """v1.13 ST7: the same step with every elem hint reset to -1 is bit-identical to the step with KELP's start elements."""
    s = p2lib.start_state(hour)
    mesh = p2lib.step_mesh()
    a, oa = _step(s, mesh, elem=s["elem0"])
    b, ob = _step(s, mesh, elem=np.full(p2lib.N_PART, -1))
    for x, y, name in zip(a[:3], b[:3], ("lon", "lat", "z")):
        assert np.array_equal(p2lib.bits(x), p2lib.bits(y)), f"{name} depends on the elem hint"
    assert np.array_equal(a[3], b[3]) and np.array_equal(a[4], b[4])
    for x, y in zip(oa, ob):
        assert np.array_equal(p2lib.bits(x), p2lib.bits(y))


@pytest.mark.parametrize("hour", [0, 120, 240], ids=["h000", "h120", "h240"])
def test_slots_kelp_does_not_evaluate_are_unchanged(hour):
    """v1.12 S4, S10: only kelp_status == ALIVE is evaluated; NOT_RELEASED (4), OUTSIDE (3) and BEACHED (2) slots keep
    lon, lat, z and both codes bit for bit, their diagnostics are 0.0, and the ALIVE slots equal the KELP outputs."""
    s = p2lib.start_state(hour)
    mesh = p2lib.step_mesh()
    status = s["status"].copy()
    reason = s["failure_reason"].copy()
    status[0:10], status[10:20], status[20:30] = 4, 3, 2
    reason[0:10], reason[10:20], reason[20:30] = 0, 1, 0
    (lon, lat, z, st, fr, _), (u, v, w) = _step(s, mesh, elem=s["elem0"], status=status, reason=reason)
    frozen = np.zeros(p2lib.N_PART, bool)
    frozen[:30] = True
    assert np.array_equal(p2lib.bits(lon[frozen]), p2lib.bits(s["lon"][frozen]))
    assert np.array_equal(p2lib.bits(lat[frozen]), p2lib.bits(s["lat"][frozen]))
    assert np.array_equal(p2lib.bits(z[frozen]), p2lib.bits(s["z"][frozen]))
    assert np.array_equal(st[frozen], status[frozen].astype(np.int8)) and np.array_equal(fr[frozen], reason[frozen])
    assert (u[frozen] == 0.0).all() and (v[frozen] == 0.0).all() and (w[frozen] == 0.0).all()
    alive = ~frozen
    assert np.array_equal(p2lib.bits(lon[alive]), p2lib.bits(s["out_lon"][alive])), "evaluated slots changed by their neighbours"


def test_step_refuses_wrong_dtypes_and_dt():
    """kelp_rk4_step: ValueError on a dtype mismatch (no cast), incl. a float32 u (v1.26 F4), and if dt is not a positive
    integer value (v1.16 T3)."""
    import dataclasses
    s = p2lib.start_state(0)
    mesh = p2lib.step_mesh()
    vel, vel_next, dtn = _payload(s)

    def call(lon=None, vel_=None, dt=1200.0):
        a = p2lib.step_args(s["lon"][:50], s["lat"][:50], s["z"][:50], s["status"][:50], s["failure_reason"][:50],
                            s["elem0"][:50])
        return si.kelp_rk4_step(a[0] if lon is None else lon, a[1], a[2], a[3], a[4], a[5], mesh,
                                vel if vel_ is None else vel_, vel_next, dtn, dt, 1.0)

    call()                                                       # control: the valid call works
    with pytest.raises(ValueError):
        call(lon=s["lon"][:50].astype(np.float32))
    with pytest.raises(ValueError):
        call(vel_=dataclasses.replace(vel, u=vel.u.astype(np.float32)))
    for bad_dt in (1200.5, 0.0, -1200.0):
        with pytest.raises(ValueError):
            call(dt=bad_dt)
