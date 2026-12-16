"""G4.3 time_blend (tolerances.yaml P4.G4.3 time_blend; MERGE_SPEC v1.48 FK4, D-084). Exact: abs 0, rel 0 (floats by bit pattern, modes and indices by value).

(1) step_scalars vs the CPU's Python float expressions (written out here from FK4: `_alpha`, the outer mode with its 1e-12 snaps, the payload's next record and
    dt_to_next, the stage weights alpha_c = c * dt / dt_to_next for c in (0, 0.5, 0.5, 1) left to right, beta_c = 1.0 - alpha_c, the stage modes) on every step of a 2-day W10
    bracket sequence: forward and backward, stop and cycle (the brackets and payloads come from resolve_time_bracket / velocity_payload);
    the refusals of `_stage_vels` and of the arguments raise ValueError before any launch;
(2) alpha = 0.37 between records 0 and 1 (OPEN-84 (a), D-151): device_step's first-stage diagnostics u, v, w (in-kernel BLEND, start state p2 start_h000.npz) equal the GPU's own
    parity kelp_rk4_step with vel = _blend_record(A, B, 0.37), vel_next = B, bit for bit at every particle (no start-element filter); F-C supplies alpha, dt, dt_to_next only;
(3) alpha = 1e-13 selects record A and alpha = 1 - 1e-13 (a backward step) record B exactly: the first-stage diagnostics equal those of the collapsed bracket on that record.
"""
import numpy as np
import pytest

import p2lib
import parcels.gpu.cuda.interfaces as ci
import parcels.kelp.run.interfaces as ri
import _gpulib as G
import _g42lib as L

DT = G.DT
DAY = 86400.0
STAGE_C = (0, 0.5, 0.5, 1)


def _b(x) -> int:
    return int(np.float64(x).view(np.uint64))


def expected(bracket, payload, dt, time_dir):
    """FK4's host scalars as plain Python float expressions: (field -> value) or None if the CPU would refuse."""
    steady = payload.idx_vel_next == -1
    if not steady and (payload.dt_to_next <= 0.0 or dt > payload.dt_to_next + 1e-9):
        return None
    alpha = 0.0 if bracket.t_b <= bracket.t_a else (bracket.t_wrapped - bracket.t_a) / (bracket.t_b - bracket.t_a)
    if bracket.idx_a == bracket.idx_b or abs(alpha) < 1e-12:
        outer = 0
    elif abs(alpha - 1.0) < 1e-12:
        outer = 1
    else:
        outer = 2
    sa, sb, sm = [], [], []
    for c in STAGE_C:
        if steady:
            a_c = 0.0
        else:
            a_c = c * dt / payload.dt_to_next
        sa.append(a_c)
        sb.append(1.0 - a_c)
        sm.append(0 if (steady or a_c < 1e-12) else (1 if a_c > 1.0 - 1e-12 else 2))
    return {"idx_a": bracket.idx_a, "idx_b": bracket.idx_b, "alpha": alpha, "beta": 1.0 - alpha, "outer_mode": outer,
            "next_record": payload.idx_vel_next, "dt_to_next": 0.0 if steady else payload.dt_to_next,
            "stage_alpha": tuple(sa), "stage_beta": tuple(sb), "stage_mode": tuple(sm), "dt": dt, "time_dir": time_dir}


def _compare(sc, exp, label):
    bad = []
    for k, v in exp.items():
        got = getattr(sc, k)
        if isinstance(v, tuple):
            ok = len(got) == len(v) and all((_b(a) == _b(b)) if isinstance(b, float) else a == b for a, b in zip(got, v))
        elif isinstance(v, float):
            ok = isinstance(got, float) and _b(got) == _b(v)
        else:
            ok = got == v and int(got) == int(v)
        if not ok:
            bad.append(f"{label}: {k}: got {got!r}, expected {v!r}")
    return bad


SEQUENCES = {
    "forward_stop": (0.0, 1, "stop"),
    "backward_stop": (2 * DAY, -1, "stop"),
    "forward_cycle": (9 * DAY, 1, "cycle"),
    "backward_cycle": (1 * DAY, -1, "cycle"),
}


@pytest.mark.parametrize("name", sorted(SEQUENCES))
def test_fk4_1_step_scalars_equal_the_cpu_expressions_on_every_step_of_a_two_day_sequence(name, record_property):
    t0, d, mode = SEQUENCES[name]
    ft = G.file_times()
    n_checked, modes = 0, {0: 0, 1: 0, 2: 0}
    bad = []
    for n in range(2 * G.STEPS_PER_DAY):
        t = t0 + d * n * DT
        br = ri.resolve_time_bracket(t, ft, mode, d)
        if br is None:
            continue
        pl = ri.velocity_payload(t, ft, mode, d)
        exp = expected(br, pl, DT, float(d))
        if exp is None:
            with pytest.raises(ValueError):
                ci.step_scalars(br, pl, DT, float(d))
            continue
        sc = ci.step_scalars(br, pl, DT, float(d))
        bad += _compare(sc, exp, f"{name} step {n} (t = {t})")
        modes[exp["outer_mode"]] += 1
        n_checked += 1
    record_property("n_steps_checked", n_checked)
    record_property("outer_modes_seen", modes)
    assert n_checked >= G.STEPS_PER_DAY, f"{name}: only {n_checked} steps had a bracket"
    assert modes[2] > 0, f"{name}: no BLEND step in the sequence (a vacuous test)"
    assert not bad, bad[:5]


def test_fk4_1_the_refusals_of_step_scalars_raise_value_error_before_any_launch():
    ft = G.file_times()
    br = ri.resolve_time_bracket(0.0, ft, "stop", 1)
    pl = ri.velocity_payload(0.0, ft, "stop", 1)
    ci.step_scalars(br, pl, DT, 1.0)                                      # the control: the valid call works
    for dt in (0.0, -1200.0, 1200.5):
        with pytest.raises(ValueError):
            ci.step_scalars(br, pl, dt, 1.0)
    for td in (0.0, 2.0, -0.5):
        with pytest.raises(ValueError):
            ci.step_scalars(br, pl, DT, td)
    with pytest.raises(ValueError):
        ci.step_scalars(br, ri.VelocityPayload(idx_vel=3, idx_vel_next=pl.idx_vel_next, dt_to_next=pl.dt_to_next), DT, 1.0)
    with pytest.raises(ValueError):
        ci.step_scalars(br, ri.VelocityPayload(idx_vel=pl.idx_vel, idx_vel_next=pl.idx_vel_next, dt_to_next=0.0), DT, 1.0)
    with pytest.raises(ValueError):
        ci.step_scalars(br, ri.VelocityPayload(idx_vel=pl.idx_vel, idx_vel_next=pl.idx_vel_next, dt_to_next=DT - 1.0), DT, 1.0)


# ------------------------------------------------------------------------------------------------- (2) / (3) on the device
def _fixture():
    return G.cref("blend/start_h000_a037.npz")


def _scalars(alpha, direction=1, t_a_idx=0, t_b_idx=1):
    """step_scalars of the bracket (0, 1) with the query time alpha * 86400 s; payload as the run path builds it."""
    t_w = alpha * DAY
    br = ri.TimeBracket(t_a_idx, t_b_idx, 0.0, DAY, t_w)
    nxt = t_b_idx if direction > 0 else t_a_idx
    dtn = (DAY - t_w) if direction > 0 else (t_w - 0.0)
    return ci.step_scalars(br, ri.VelocityPayload(t_a_idx, nxt, dtn), DT, float(direction))


def _collapsed(record, direction=1):
    t = record * DAY
    return ci.step_scalars(ri.TimeBracket(record, record, t, t, t), ri.VelocityPayload(record, -1, 0.0), DT, float(direction))


def _start():
    """The START state (lon, lat, z, status, failure_reason, elem0) of the 10,000 particles: p2/kelp_step/start_h000.npz (OPEN-79, D-142; F-C's
    lon / lat / z / kelp_status / failure_reason / elem are after-step values, MERGE_SPEC v1.65 F-C (2))."""
    return p2lib._npz(p2lib.STEP_DIR / "start_h000.npz", "p2 kelp_step start_h000")


def _host_from_fixture(f):
    s = _start()
    assert len(s["lon"]) == len(f["u"]) and (np.asarray(f["particle_id"]) == np.arange(len(s["lon"]))).all()
    return L.host_soa_from(s["lon"], s["lat"], s["z"], np.asarray(s["status"], np.int8), s["failure_reason"], particle_id=f["particle_id"])


def test_fk4_2_first_stage_diagnostics_at_alpha_037_equal_the_cpu_blend_bit_for_bit(record_property):
    """OPEN-84 (a), D-151: device_step (in-kernel BLEND) vs the GPU's own parity kelp_rk4_step on vel = _blend_record(A, B, 0.37), vel_next = B,
    forward, dt / dt_to_next from F-C; bit for bit at every particle of p2 start_h000.npz, no start-element filter. F-C's u, v, w are not compared."""
    from parcels.kelp.run._run import _blend_record               # an input builder (CR7), not a reference
    f = _fixture()
    alpha = float(f["alpha"])
    dt, dtn = float(f["dt"]), float(f["dt_to_next"])
    assert alpha == 0.37 and dt == DT and dtn == DAY
    sc = ci.step_scalars(ri.TimeBracket(0, 1, 0.0, DAY, alpha * DAY), ri.VelocityPayload(0, 1, dtn), DT, 1.0)
    assert sc.alpha == alpha and sc.outer_mode == 2, f"the bracket must reproduce the fixture's alpha bit for bit: {sc.alpha!r}"
    host = _host_from_fixture(f)
    out = L.step_once(host, scalars=sc, diagnostics=True)
    st = _start()
    rec_a, rec_b = p2lib.record_velocity_fixw(0), p2lib.record_velocity_fixw(1)
    vel = _blend_record(rec_a, rec_b, alpha)
    lon, lat, z, status, reason, elem = p2lib.step_args(st["lon"], st["lat"], st["z"], st["status"], st["failure_reason"], st["elem0"])
    ref = ci.kelp_rk4_step(lon, lat, z, status, reason, elem, G.gpu_step_mesh(), vel, rec_b, dtn, dt, 1.0)
    n = len(lon)
    assert n == len(out["diag_u"]) and n > 0
    bad = {k: np.nonzero(G.differing(out[f"diag_{k}"], np.asarray(ref[i])))[0][:5].tolist() for i, k in enumerate("uvw")}
    record_property("n_particles_compared", n)
    assert not any(bad.values()), f"first-stage diagnostics differ from the GPU parity step on the CPU-blended field at alpha = 0.37: {bad}"
    assert np.isfinite(out["diag_u"]).any() and G.differing(np.asarray(ref[0]), np.zeros(n)).any(), "a vacuous comparison"


def test_fk4_3_alpha_1e_minus_13_selects_record_a_and_one_minus_1e_minus_13_selects_record_b_exactly(record_property):
    f = _fixture()
    host = _host_from_fixture(f)
    a, b = L.records01()
    alive = np.asarray(_start()["status"]) == ri.KelpStatus.ALIVE
    sc_a = _scalars(1e-13, +1)
    sc_b = _scalars(1.0 - 1e-13, -1)
    assert sc_a.outer_mode == 0 and sc_b.outer_mode == 1, (sc_a.outer_mode, sc_b.outer_mode)
    near_a = L.step_once(host, scalars=sc_a, diagnostics=True)
    only_a = L.step_once(host, scalars=_collapsed(0), slots=(a, a), diagnostics=True)
    near_b = L.step_once(host, scalars=sc_b, diagnostics=True)
    only_b = L.step_once(host, scalars=_collapsed(1, -1), slots=(b, b), diagnostics=True)
    for tag, x, y in (("A", near_a, only_a), ("B", near_b, only_b)):
        bad = {k: int(G.differing(x[f"diag_{k}"][alive], y[f"diag_{k}"][alive]).sum()) for k in "uvw"}
        record_property(f"n_differing_{tag}", bad)
        assert not any(bad.values()), f"alpha near {tag}: the first stage is not exactly record {tag}'s: {bad}"
    # the test of the test: the two records differ at the first stage, so selecting the wrong one would be seen
    assert G.differing(only_a["diag_u"][alive], only_b["diag_u"][alive]).any()
