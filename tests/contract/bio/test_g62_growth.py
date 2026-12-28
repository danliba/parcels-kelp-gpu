"""G6.2 growth and stage (tolerances.yaml P6.G6.2 growth_recursion, growth_closed_form, stage_transitions;
MERGE_SPEC v1.86 GR1-GR6, v1.83 BS1, BS8, v1.84 BC1 conversions). DRAFT (P6-T2a2), not frozen.

CPU twin `bio_apply` driven step by step at the function level, every other process neutral (lethal none, beaching off,
vmax 0, Kc 0, constant-mode sub-steps 1); references are Python float recursions and Python Fractions computed here.

TEST INPUTS (recorded): dt 1200 s (2160 steps = 30 days) unless a test says otherwise; lengths init 1.0 / hatch 2.5 /
feeding 4.5 mm; C1 = 0.1 mm/d, C2 = 0.02 mm/d/degC, T_thres = 10 degC; temperatures are float32 tracer values (stored
float32, widened exactly): constants -5, 5, 10, 12.5, 18, 40 degC and, per step, random float32 values in [-5, 40] (seed
6202); larvae sit at the middle of distinct levels of the deepest full column (T by level).
"""
from __future__ import annotations

from fractions import Fraction

import numpy as np

import parcels.gpu.bio.interfaces as bi
import _biolib as B

DT = 1200.0
NSTEPS = 2160
C1, C2, TTHRES = 0.1, 0.02, 10.0
CONST_T = (-5.0, 5.0, 10.0, 12.5, 18.0, 40.0)
N_VAR = 6                                            # larvae with a fresh random T at every step


def _setup(st=None, length0=1.0):
    j, i = B.columns()["deep"]
    k = np.arange(len(CONST_T) + N_VAR)
    z = B.level_z(k)
    lv = B.Larvae.in_column(j, i, z, B.make_bsoa(len(k), stage=2, length=length0))
    field = B.empty_temp_field()
    tlev = np.zeros(field.shape[0])
    tlev[: len(CONST_T)] = CONST_T
    tlev[len(CONST_T): len(CONST_T) + N_VAR] = 20.0
    B.set_column_temp(field, j, i, tlev)
    st = st or B.settings(growth_c1_mm_per_day=C1, growth_c2_mm_per_day_per_degc=C2, growth_t_thres_degc=TTHRES)
    run = B.Run(st, DT, lv, tracer=bi.RecordTracer(0, field))
    return j, i, field, lv, run


def _ref_stage(L, hatch, feeding):
    return np.where(L < feeding, 2, 3).astype(np.int8)                 # hatched larvae (GR4; eggs: GR8)


def test_gr2_host_constants_follow_the_conversions():
    """GR2 / BC1: dt_days = abs(dt) / 86400.0 in Python float; d_steps, dz_max_m and the passed settings (growth_recursion:
    same scalars on both builds)."""
    st = B.settings(growth_c1_mm_per_day=C1, growth_c2_mm_per_day_per_degc=C2, growth_t_thres_degc=TTHRES,
                    lethal_exposure_hours=1.0, vmax_m_per_s=0.01)
    for dt in (1200.0, -1200.0):
        c = bi.biology_constants(st, dt)
        assert c.dt_s == dt and c.abs_dt_s == 1200.0
        assert B.same_bits(np.float64(c.dt_days), np.float64(1200.0 / 86400.0)), "GR2: dt_days != abs(dt) / 86400.0"
        assert c.d_steps == 3                                           # ceil(1 h * 3600 / 1200)
        assert B.same_bits(np.float64(c.dz_max_m), np.float64(0.01 * 1200.0))
        assert (c.growth_c1, c.growth_c2, c.growth_t_thres) == (C1, C2, TTHRES)
        assert (c.length_hatch_mm, c.length_feeding_mm) == (2.5, 4.5)


def test_gr1_recursion_constant_and_varying_T_bitwise(record_property):
    """P6.G6.2 growth_recursion + stage_transitions (abs 0, rel 0): GR1 recursion bitwise vs the Python float recursion
    for 2160 steps at constant T (6 larvae, T below / at / above T_thres) and varying T (6 larvae, random float32 in
    [-5, 40] each step); GR6 L never decreases; T < T_thres grows at the T_thres rate exactly; GR4 / GR5 stage and
    bio_stage_steps per step; BS8 (2) ages count."""
    assert B.entry_is_exact("growth_recursion") and B.entry_is_exact("stage_transitions")
    j, i, field, lv, run = _setup()
    n = len(lv.z)
    rng = np.random.default_rng(6202)
    dtd = DT / 86400.0
    ref_L = np.full(n, 1.0)
    ref_stage = np.full(n, 2, np.int8)
    ref_ss = np.zeros(n, np.int32)
    prevL = ref_L.copy()
    kvar = np.arange(len(CONST_T), n)
    bad_L = bad_stage = bad_ss = bad_age = n_mono = 0
    L_rows = []
    for step in range(NSTEPS):
        tvar = rng.uniform(-5.0, 40.0, N_VAR).astype(np.float32)
        B.set_levels(field, kvar, tvar)
        T = np.concatenate([np.asarray(CONST_T, np.float32), tvar]).astype(np.float64)
        run.step(step)
        teff = np.maximum(T, TTHRES)
        ref_L = np.array([B.growth_recursion(L, [t], C1, C2, TTHRES, dtd)[0] for L, t in zip(ref_L, T)])
        stage = _ref_stage(ref_L, 2.5, 4.5)
        ref_ss = np.where(stage != ref_stage, 0, ref_ss + 1).astype(np.int32)
        ref_stage = stage
        b = lv.bsoa
        bad_L += int(np.count_nonzero(B.bits(b.bio_length) != B.bits(ref_L)))
        bad_stage += int(np.count_nonzero(b.bio_stage != ref_stage))
        bad_ss += int(np.count_nonzero(b.bio_stage_steps != ref_ss))
        bad_age += int(np.count_nonzero(b.bio_age_steps != step + 1))
        n_mono += int(np.count_nonzero(b.bio_length < prevL))
        prevL = b.bio_length.copy()
        L_rows.append(b.bio_length.copy())
    assert bad_L == 0, f"GR1: {bad_L} (step, larva) lengths differ bitwise from the Python recursion"
    assert bad_stage == 0 and bad_ss == 0, f"GR4 / GR5: stage mismatches {bad_stage}, stage_steps mismatches {bad_ss}"
    assert bad_age == 0, "BS8 (2): bio_age_steps is not the number of completed steps"
    assert n_mono == 0, "GR6: a length decreased"
    L = np.array(L_rows)
    assert np.array_equal(B.bits(L[:, 0]), B.bits(L[:, 2])), "T = -5 must grow at exactly the T_thres rate (T = 10 larva)"
    assert np.array_equal(B.bits(L[:, 1]), B.bits(L[:, 2])), "T = 5 must grow at exactly the T_thres rate"
    record_property("steps", NSTEPS)
    record_property("final_length_mm_by_larva", [float(x) for x in L[-1]])


def test_gr1_closed_form_constant_T(record_property):
    """P6.G6.2 growth_closed_form (rel 1.0e-12, approved D-270 F4, never changed): constant T, 2160 steps, max over steps
    of abs(L_n - (L_0 + n r dt_d)) <= rel * L_n with the closed form evaluated exactly (Fractions of the float64 inputs)."""
    tol = B.tolerance("growth_closed_form")
    assert float(tol["rel"]) == 1.0e-12 and float(tol["abs"]) == 0.0
    j, i, field, lv, run = _setup()
    tvals = np.asarray(CONST_T, np.float32).astype(np.float64)
    nc = len(tvals)
    dtd = Fraction(DT / 86400.0)
    r = [Fraction(C1) + Fraction(C2) * Fraction(max(float(t), TTHRES)) for t in tvals]
    worst = Fraction(0)
    for step in range(NSTEPS):
        run.step(step)
        L = lv.bsoa.bio_length
        for q in range(nc):
            exact = Fraction(1.0) + (step + 1) * r[q] * dtd
            dev = abs(Fraction(float(L[q])) - exact) / Fraction(float(L[q]))
            worst = max(worst, dev)
    record_property("max_relative_deviation", float(worst))
    assert worst <= Fraction(float(tol["rel"])), f"max relative deviation {float(worst):.3e} > {tol['rel']}"


def test_gr3_gr4_gr5_exact_landing_and_skipped_stage():
    """GR4 / GR5 / BS1 (stage_transitions, exact): dt = 43200 s (dt_d = 0.5 exactly), C1 = 1.0, C2 = 0: L moves in exact
    steps of 0.5 mm. hatch 3.6, feeding 4.0 mm. Larva A: L0 0.5 (stage 2; stage 3 at L == 4.0 exactly); larva B: L0 3.8;
    larva C: L0 3.5 lands exactly on 4.0 in one step; D: an egg at F = 0.9 hatches in step 1 to 3.6 + 0.5 mm and skips
    stage 2. stage_steps sequence ..., k, 0, 1, ... around a transition."""
    st = B.settings(length_hatch_mm=3.6, length_feeding_mm=4.0, growth_c1_mm_per_day=1.0,
                    growth_c2_mm_per_day_per_degc=0.0, growth_t_thres_degc=10.0)
    j, i = B.columns()["deep"]
    z = B.level_z(np.arange(4))
    lv = B.Larvae.in_column(j, i, z, B.make_bsoa(4, stage=np.array([2, 2, 2, 1]), length=0.0))
    lv.bsoa.bio_length[:] = [0.5, 3.8, 3.5, -0.9]
    field = B.empty_temp_field()
    B.set_column_temp(field, j, i, np.full(field.shape[0], 15.0))
    run = B.Run(st, 43200.0, lv, tracer=bi.RecordTracer(0, field))
    assert run.constants.dt_days == 0.5
    L = np.array([0.5, 3.8, 3.5, 3.6])                     # D: the length at hatching, before that step's growth
    stage = np.array([2, 2, 2, 1], np.int8)
    ss = np.zeros(4, np.int32)
    seq_a = []
    for step in range(14):
        run.step(step)
        L = L + 0.5
        new = np.where(L < 4.0, 2, 3).astype(np.int8)
        ss = np.where(new != stage, 0, ss + 1).astype(np.int32)
        stage = new
        b = lv.bsoa
        assert np.array_equal(B.bits(b.bio_length), B.bits(L))
        assert np.array_equal(b.bio_stage, stage), f"step {step}: stage {b.bio_stage} != {stage}"
        assert np.array_equal(b.bio_stage_steps, ss), f"step {step}: stage_steps {b.bio_stage_steps} != {ss}"
        seq_a.append((int(b.bio_stage[0]), int(b.bio_stage_steps[0])))
        assert int(b.bio_stage[3]) == 3, "the egg that hatched above length_feeding_mm skips stage 2"
    # larva A: 0.5 + 0.5 n == 4.0 at n = 7 -> stage 3 at step 7 with stage_steps 0 (the step of the transition)
    assert seq_a[5] == (2, 6) and seq_a[6] == (3, 0) and seq_a[7] == (3, 1)
    # larva C: 3.5 + 0.5 == 4.0 exactly -> stage 3 at step 1 (stage_steps 0 then 1, 2, ...)
    assert int(lv.bsoa.bio_stage[2]) == 3


def test_gr3_yolk_sac_and_feeding_grow_by_the_same_law_eggs_do_not():
    """GR3 (D-308): stages 2 and 3 at the same length gain the same dL in one step (bitwise); an egg beside them does not
    grow: its column goes down by its development (GR9) and it stays stage 1."""
    st = B.settings(growth_c1_mm_per_day=C1, growth_c2_mm_per_day_per_degc=C2, growth_t_thres_degc=TTHRES,
                    length_hatch_mm=2.5, length_feeding_mm=4.5)
    j, i = B.columns()["deep"]
    z = B.level_z(np.arange(3))
    lv = B.Larvae.in_column(j, i, z, B.make_bsoa(3, stage=np.array([1, 2, 3]), length=3.0))
    field = B.empty_temp_field()
    B.set_column_temp(field, j, i, np.full(field.shape[0], 16.0))
    run = B.Run(st, DT, lv, tracer=bi.RecordTracer(0, field))
    run.step(0)
    ref = B.growth_recursion(3.0, [16.0], C1, C2, TTHRES, DT / 86400.0)[0]
    assert all(B.same_bits(np.float64(x), np.float64(ref)) for x in lv.bsoa.bio_length[1:])
    b_egg, f0 = B.egg_host(st, DT)
    assert B.same_bits(np.float64(lv.bsoa.bio_length[0]), np.float64(0.0 - f0 * B.bio_exp_ref(b_egg * 16.0)))
    assert int(lv.bsoa.bio_stage[0]) == 1
