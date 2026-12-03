"""G5.1 time_interp_wrap (tolerances.yaml P5.G5.1 time_interp_wrap; MERGE_SPEC v1.70 RW2, v1.69 FW3, v1.48 FK4). Exact: abs 0, rel 0 (floats by bit pattern, modes and indices
by value).

(1) FW3 literals: the bracket and alpha of the CPU's `resolve_time_bracket` (cycle mode, M31's 31 daily records) at t = 2,592,000, 2,635,200, 2,678,399 and 2,678,400 s are
    (30, 0, 0.0), (30, 0, 0.5), (30, 0, 86399/86400), (0, 1, 0.0), with t_a = 2,592,000 and t_b = 2,678,400 s in the wrap bracket.
(2) RW2 (1): `step_scalars` equals FK4's plain Python float expressions (_streamlib.expected_scalars) on EVERY step of the cycle run day 28 -> 34 (t = 2,419,200 + n * 1200 s,
    n = 0 .. 431), including every step in the wrap bracket (30, 0) and the change to (0, 1); the record indices equal FW3's rule written out from the contract
    (_streamlib.fw3_bracket). The brackets and payloads come from the CPU's resolve_time_bracket / velocity_payload.
(3) RW2 (2): at alpha = 0.37 in the wrap bracket (records 30 and 0 of M31, uploaded through the GPU `load_record`), device_step's first-stage diagnostics u, v, w (the in-kernel
    BLEND, start state p2 start_h000.npz, every particle) equal the GPU's own parity `kelp_rk4_step` on vel = the CPU blend of records 30 and 0 at 0.37 (p2lib.blend_velocity,
    KELP's rule), vel_next = record 0, bit for bit; a bracket clipped to (30, 30) gives a different field (the test of the test).
No CPU run happens here (CR7): the CPU enters only as input builders (resolve_time_bracket, velocity_payload, face_velocities, the W twins).
"""
import numpy as np
import pytest

import p2lib
import parcels.gpu.cuda.interfaces as ci
import parcels.kelp.run.interfaces as ri
import _gpulib as G
import _g42lib as L
import _streamlib as S

DAY, DT = S.DAY, S.DT
CYC = S.CASES["cycle"]
N_STEPS = int(round(CYC["runtime"] / CYC["dt"]))


def test_the_tolerance_entry_is_exact():
    assert not S.exact_entry_problems(S.tol("P5", "G5.1", "time_interp_wrap")), S.exact_entry_problems(S.tol("P5", "G5.1", "time_interp_wrap"))


def test_fw3_the_cpu_bracket_and_alpha_at_the_wrap_literals():
    cases = [(2_592_000.0, (30, 0), 0.0), (2_635_200.0, (30, 0), 0.5), (2_678_399.0, (30, 0), 86399 / 86400), (2_678_400.0, (0, 1), 0.0)]
    bad = []
    for t, idx, alpha in cases:
        br = S.bracket(t, 1, "cycle")
        got_alpha = 0.0 if br.t_b <= br.t_a else (br.t_wrapped - br.t_a) / (br.t_b - br.t_a)
        if (br.idx_a, br.idx_b) != idx or S.fbits(got_alpha) != S.fbits(alpha):
            bad.append(f"t = {t}: got ({br.idx_a}, {br.idx_b}, {got_alpha!r}), expected ({idx[0]}, {idx[1]}, {alpha!r})")
        if idx == (30, 0):
            if (br.t_a, br.t_b) != (2_592_000.0, 2_678_400.0):
                bad.append(f"t = {t}: wrap bracket times ({br.t_a}, {br.t_b}) != (2592000.0, 2678400.0)")
    assert not bad, bad


def test_rw2_1_step_scalars_equal_the_cpu_expressions_on_every_step_of_the_cycle_run_day_28_to_34(record_property):
    ft = S.m31_file_times()
    bad, n_checked, n_wrap, n_after, modes = [], 0, 0, 0, {0: 0, 1: 0, 2: 0}
    for n in range(N_STEPS):
        t = CYC["t0"] + n * CYC["dt"]
        br = ri.resolve_time_bracket(t, ft, "cycle", 1)
        assert br is not None, f"cycle mode has a bracket at every time (t = {t})"
        pl = ri.velocity_payload(t, ft, "cycle", 1)
        exp = S.expected_scalars(br, pl, DT, 1.0)
        if exp is None:
            with pytest.raises(ValueError):
                ci.step_scalars(br, pl, DT, 1.0)
            continue
        sc = ci.step_scalars(br, pl, DT, 1.0)
        bad += S.scalars_problems(sc, exp, f"step {n} (t = {t})")
        want = S.fw3_bracket(t)
        if (sc.idx_a, sc.idx_b) != want:
            bad.append(f"step {n} (t = {t}): bracket ({sc.idx_a}, {sc.idx_b}) != FW3's {want}")
        n_wrap += want == (30, 0)
        n_after += want == (0, 1)
        modes[exp["outer_mode"]] += 1
        n_checked += 1
    record_property("n_steps_checked", n_checked)
    record_property("n_steps_in_wrap_bracket", n_wrap)
    record_property("outer_modes_seen", modes)
    assert n_checked == N_STEPS, f"only {n_checked} of {N_STEPS} steps were checked"
    assert n_wrap > 0 and n_after > 0, "the run must have steps in the wrap bracket (30, 0) and in (0, 1) after it (a vacuous test otherwise)"
    assert modes[2] > 0 and modes[0] > 0
    assert not bad, bad[:5]


def test_the_step_scalars_comparison_reports_a_wrap_bracket_clipped_to_30_30():
    ft = S.m31_file_times()
    t = 30 * DAY + round(ALPHA * DAY)
    br = ri.resolve_time_bracket(t, ft, "cycle", 1)
    pl = ri.velocity_payload(t, ft, "cycle", 1)
    exp = S.expected_scalars(br, pl, DT, 1.0)
    assert (br.idx_a, br.idx_b) == (30, 0) and exp is not None
    assert not S.scalars_problems(ci.step_scalars(br, pl, DT, 1.0), exp, "control")
    clipped = ri.TimeBracket(30, 30, br.t_a, br.t_b, br.t_wrapped)
    try:
        sc = ci.step_scalars(clipped, pl, DT, 1.0)
    except ValueError:
        return                                       # refused outright: a scratch build with the clipped bracket cannot pass either
    probs = S.scalars_problems(sc, exp, "clipped")
    assert any("idx_b" in p for p in probs), probs


# ------------------------------------------------------------------------------------------------------------- (3) the device blend in the wrap bracket
ALPHA = 0.37


def _wrap_scalars():
    ft = S.m31_file_times()
    t_w = 30 * DAY + round(ALPHA * DAY)                                  # 2,623,968 s: alpha = 31968 / 86400 = 0.37
    br = ri.resolve_time_bracket(t_w, ft, "cycle", 1)
    pl = ri.velocity_payload(t_w, ft, "cycle", 1)
    return br, pl, ci.step_scalars(br, pl, DT, 1.0)


def _start_host():
    s = p2lib.start_state(0)
    return s, L.host_soa_from(s["lon"], s["lat"], s["z"], np.asarray(s["status"], np.int8), s["failure_reason"])


def test_rw2_2_first_stage_diagnostics_at_alpha_037_in_the_wrap_bracket_equal_the_cpu_blend_bit_for_bit(record_property):
    br, pl, sc = _wrap_scalars()
    assert (br.idx_a, br.idx_b) == (30, 0) and pl.idx_vel == 30 and pl.idx_vel_next == 0
    assert sc.alpha == ALPHA and sc.outer_mode == 2, f"the bracket must give alpha = 0.37 bit for bit and a BLEND: {sc.alpha!r}, {sc.outer_mode}"
    (slot30, slot0), _keep = S.m31_slots(30, 0)
    s, host = _start_host()
    out = L.step_once(host, scalars=sc, slots=(slot30, slot0), diagnostics=True)
    rec30, rec0 = S.cpu_record_m31(30), S.cpu_record_m31(0)
    vel = p2lib.blend_velocity(rec30, rec0, sc.alpha)
    lon, lat, z, status, reason, elem = p2lib.step_args(s["lon"], s["lat"], s["z"], s["status"], s["failure_reason"], s["elem0"])
    ref = ci.kelp_rk4_step(lon, lat, z, status, reason, elem, G.gpu_step_mesh(), vel, rec0, float(pl.dt_to_next), DT, 1.0)
    n = len(lon)
    assert n == len(out["diag_u"]) and n > 0
    bad = {k: np.nonzero(G.differing(out[f"diag_{k}"], np.asarray(ref[i])))[0][:5].tolist() for i, k in enumerate("uvw")}
    record_property("n_particles_compared", n)
    assert not any(bad.values()), f"first-stage diagnostics differ from the GPU parity step on the CPU-blended field of records 30 and 0 at alpha = 0.37: {bad}"
    assert np.isfinite(out["diag_u"]).any() and G.differing(np.asarray(ref[0]), np.zeros(n)).any(), "a vacuous comparison"


def test_rw2_2_the_test_of_the_test_a_bracket_clipped_to_30_30_gives_a_different_field():
    br, pl, sc = _wrap_scalars()
    (slot30, slot0), _keep = S.m31_slots(30, 0)
    s, host = _start_host()
    out = L.step_once(host, scalars=sc, slots=(slot30, slot0), diagnostics=True)
    rec30 = S.cpu_record_m31(30)
    vel = p2lib.blend_velocity(rec30, rec30, sc.alpha)                    # the clipped bracket: record 30 on both sides
    lon, lat, z, status, reason, elem = p2lib.step_args(s["lon"], s["lat"], s["z"], s["status"], s["failure_reason"], s["elem0"])
    ref = ci.kelp_rk4_step(lon, lat, z, status, reason, elem, G.gpu_step_mesh(), vel, rec30, float(pl.dt_to_next), DT, 1.0)
    assert G.differing(out["diag_u"], np.asarray(ref[0])).any(), "records 30 and 0 must differ at the first stage, or the wrap test cannot see a wrong bracket"
