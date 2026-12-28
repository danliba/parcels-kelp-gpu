"""G6.2 death records, early exit, beaching, release values (tolerances.yaml P6.G6.2 death_record; MERGE_SPEC v1.83 BS1,
BS2, BS3, BS4, BS5, BS6 (3), BS7, BS9, BS11, v1.91 BO1 death time). DRAFT (P6-T2a2), not frozen.

Function-level tests of the CPU twin (`bio_apply`, `bio_record_exit`, `bio_death_time`, `release_biology`,
`allocate_biology_soa`, `check_fixed_dt`). The run-path items of the same rows (a second execute with another dt, the
release / activation timing of BS11 in a run, the output file) need the run loop and belong to G6.6 / G6.7 tests.

TEST INPUTS (recorded): dt 1200 s; ring element = the first dry-ring element whose centre find_elements finds in itself;
larvae at z = 0.0 in the ring (H_e = 0); stage 0 / 4 slots carry arbitrary Kc 0.5 m^2/s, vmax 1000 m/s, T 15 degC.
"""
from __future__ import annotations

import numpy as np
import pytest

import parcels.gpu.bio.interfaces as bi
import _biolib as B

DT = 1200.0


def _ring_rig(beaching, n=2, length0=1.0, stage=1):
    e = B.ring_element()
    lon, lat = B.elem_centre(e)
    bs = B.make_bsoa(n, stage=np.resize(stage, n), length=length0)
    lv = B.Larvae(np.full(n, lon), np.full(n, lat), np.zeros(n), bs)
    st = B.settings(beaching=beaching, growth_c1_mm_per_day=0.5, growth_c2_mm_per_day_per_degc=0.0)
    run = B.Run(st, DT, lv, tracer=bi.RecordTracer(0, B.empty_temp_field()))    # all NaN: a dry element has no T
    return e, lv, run


def test_bs2_dead_and_reserved_stage_slots_are_returned_unchanged(record_property):
    """BS2 (death_record, bitwise): a slot with stage 0 and one with stage 4, arbitrary other inputs (T 15, Kc 0.5, vmax
    1000, beaching on, D = 0): every output (z, status, reason, every biology column) bitwise equal to the input; a
    stage-1 larva beside them in the same call is processed."""
    assert B.entry_is_exact("death_record")
    st = B.settings(lethal_cold_degc=(20.0,), lethal_exposure_hours=0.0, vmax_m_per_s=1.0e3, kz_constant_m2_per_s=0.5,
                    beaching=True, growth_c1_mm_per_day=10.0)
    j, i = B.columns()["deep"]
    z = B.mid_level_z(j, i, np.arange(3)) + 0.123
    bs = B.make_bsoa(3, stage=np.array([0, 4, 1]), length=np.array([2.0, 3.0, 1.0]), age=np.array([5, 6, 0]),
                     stage_steps=np.array([2, 3, 0]), out_steps=np.array([1, 2, 0]), cause=np.array([1, 0, 0]))
    lv = B.Larvae.in_column(j, i, z, bs)
    field = B.empty_temp_field()
    B.set_column_temp(field, j, i, np.full(field.shape[0], 15.0))
    run = B.Run(st, DT, lv, tracer=bi.RecordTracer(0, field))
    before = B.snapshot(lv)
    run.step(0)
    after = B.snapshot(lv)
    for key in before:
        assert B.same_bits(after[key][:2], before[key][:2]), f"BS2: {key} of a stage 0 / 4 slot changed"
    assert after["age"][2] == 1, "the stage-1 larva in the same call was not processed"


def test_bs4_death_time_derivation_exact_and_backward_runs():
    """BS4 / BO1: t_death = t_release + bio_age_steps * dt where bio_stage == 0, NaN where bio_stage > 0; dt signed (a
    backward run counts back); exact (integers < 2^53 times an integer dt). A death in the hook has the age of the death
    step (= the step end); a domain exit has the age of the completed steps (= the step start)."""
    t_rel = np.array([0.0, 3600.0, -7200.0, 1.0e9, 5.0])
    stage = np.array([0, 3, 0, 0, 1], np.int8)
    age = np.array([4, 10, 0, 1234567, 3], np.int32)
    for dt in (1200.0, -1200.0, 600.0):
        out = bi.bio_death_time(t_rel, stage, age, dt)
        ref = np.where(stage == 0, t_rel + age.astype(np.float64) * dt, np.nan)
        assert out.dtype == np.float64 and out.shape == t_rel.shape
        assert B.same_bits(out, ref), f"dt {dt}: {out} != {ref}"
    # lethal death in step n of a larva released at step r: t_death = t_release + (n - r + 1) dt  (the step end)
    out = bi.bio_death_time(np.array([2 * DT]), np.array([0], np.int8), np.array([5], np.int32), DT)
    assert out[0] == 2 * DT + 5 * DT


def test_bs4_check_fixed_dt_refuses_another_dt_naming_both_values():
    """BS4 / BS12 / D-270 F2: check_fixed_dt returns None iff the dts are equal; else ValueError naming `dt`, both values
    and "MERGE_SPEC v1.83 BS4" (FIXED_DT_ROW)."""
    assert bi.check_fixed_dt(1200.0, 1200.0) is None
    with pytest.raises(ValueError) as ei:
        bi.check_fixed_dt(1200.0, 600.0)
    msg = str(ei.value)
    assert "dt" in msg and "1200" in msg and "600" in msg and "MERGE_SPEC v1.83 BS4" in msg and bi.FIXED_DT_ROW in msg
    with pytest.raises(ValueError):
        bi.check_fixed_dt(1200.0, -1200.0)


def test_bs9_beaching_true_kills_in_a_dry_ring_element_and_freezes():
    """BS9 (death_record): beaching true, a larva in a ring element (nlev 0): kelp_status DEAD 5, failure_reason NONE,
    bio_cause 2, bio_stage 0 after step 1; the age was incremented (BS8 (2)); no growth; position bitwise the ring
    position (z 0.0); 10 more steps change nothing (BS2)."""
    e, lv, run = _ring_rig(beaching=True)
    assert e >= int(B.smesh().n_wet)
    lon0, lat0, z0 = lv.lon.copy(), lv.lat.copy(), lv.z.copy()
    run.step(0)
    s = B.snapshot(lv)
    assert list(s["status"]) == [B.DEAD] * 2 and list(s["reason"]) == [0, 0]
    assert list(s["cause"]) == [2, 2] and list(s["stage"]) == [0, 0] and list(s["age"]) == [1, 1]
    assert B.same_bits(s["length"], np.zeros(2)) and B.same_bits(s["z"], z0)                 # eggs: column +0.0
    assert B.same_bits(lv.lon, lon0) and B.same_bits(lv.lat, lat0)
    for step in range(1, 11):
        run.step(step)
        t = B.snapshot(lv)
        for key in s:
            assert B.same_bits(t[key], s[key]), f"step {step}: {key} changed after the death"


def test_bs9_beaching_false_stays_alive_with_the_ts4_land_rule():
    """BS9 + TS4 (temperature_land): beaching false, an egg and a yolk-sac larva in a ring element stay ALIVE with z 0.0
    for 3 steps; T is NaN there: no development and no growth (columns bitwise unchanged), bio_out_steps unchanged, the age
    counts; bio_temperature stays NaN; the KELP codes stay NONE; bio_cause is 2 with a positive stage ("beached, alive",
    D-308)."""
    e, lv, run = _ring_rig(beaching=False, length0=np.array([0.0, 1.5]), stage=np.array([1, 2]))
    for step in range(3):
        run.step(step)
        s = B.snapshot(lv)
        assert list(s["status"]) == [B.ALIVE] * 2 and list(s["stage"]) == [1, 2] and list(s["cause"]) == [2, 2]
        assert list(s["reason"]) == [0, 0]
        assert B.same_bits(s["length"], np.array([0.0, 1.5])) and B.same_bits(s["z"], np.zeros(2))
        assert list(s["out"]) == [0, 0] and list(s["age"]) == [step + 1] * 2


def test_bs6_3_bio_record_exit_marks_only_alive_to_outside_with_a_living_stage():
    """BS6 (3) / BS7: for each slot with status_before ALIVE, status_after OUTSIDE and 1 <= bio_stage <= 3: bio_stage 0,
    bio_cause 3; nothing else changes (age, length, counters, other slots, other columns)."""
    A, O, N, D_ = B.ALIVE, B.OUTSIDE, B.NOT_RELEASED, B.DEAD
    before = np.array([A, A, A, A, A, A, N, D_, A], np.int8)
    after = np.array([O, O, O, A, D_, O, O, D_, O], np.int8)
    stage = np.array([1, 2, 3, 3, 3, 0, 1, 0, 4], np.int8)
    bs = B.make_bsoa(9, stage=stage, length=np.arange(9) + 1.0, age=np.arange(9) + 10, stage_steps=np.arange(9) + 3,
                     out_steps=np.arange(9), cause=np.array([0, 0, 0, 0, 1, 1, 0, 1, 0]))
    ref = {k: np.array(getattr(bs, k)) for k in
           ("bio_stage", "bio_cause", "bio_age_steps", "bio_stage_steps", "bio_length", "bio_out_steps")}
    slots = np.arange(9, dtype=np.int64)
    bi.bio_record_exit(bs, slots, before, after)
    want_dead = np.array([1, 1, 1, 0, 0, 0, 0, 0, 0], bool)
    exp_stage, exp_cause = ref["bio_stage"].copy(), ref["bio_cause"].copy()
    exp_stage[want_dead] = 0
    exp_cause[want_dead] = 3
    assert np.array_equal(bs.bio_stage, exp_stage) and np.array_equal(bs.bio_cause, exp_cause)
    for k in ("bio_age_steps", "bio_stage_steps", "bio_out_steps"):
        assert np.array_equal(getattr(bs, k), ref[k]), k
    assert B.same_bits(bs.bio_length, ref["bio_length"])
    # a subset of slots: only those listed are touched
    bs2 = B.make_bsoa(4, stage=2)
    bi.bio_record_exit(bs2, np.array([1, 3], np.int64), np.array([A, A], np.int8), np.array([O, O], np.int8))
    assert list(bs2.bio_stage) == [2, 0, 2, 0] and list(bs2.bio_cause) == [0, 3, 0, 3]


def test_bs11_release_values_and_allocation():
    """BS11 / BS3: release_biology writes bio_stage 1, bio_length = +0.0 (F = 0, GR9), bio_temperature NaN, every other
    column 0 at the given slots only; ValueError naming slots outside [0, capacity); allocate_biology_soa: FREE slots,
    every column 0 (temperature NaN), dtypes of BIOLOGY_COLUMNS, ValueError for capacity < 1 or another dtype."""
    # T1' (D-273 M2, BS3, BS10, BO8): bio_temperature is float32 only; np.float64 is a ValueError (stub docstring)
    soa = bi.allocate_biology_soa(6, np.float32)
    assert soa.capacity == 6
    for name, dt in bi.BIOLOGY_COLUMNS.items():
        col = getattr(soa, name)
        assert col.dtype == np.dtype(dt) and col.shape == (6,) and not col.any(), name
    assert soa.bio_temperature.dtype == np.float32 and soa.bio_temperature.shape == (6,)
    assert (soa.bio_temperature.view(np.uint32) == 0x7FC00000).all(), "FREE bio_temperature is the float32 NaN constant"
    assert bi.allocate_biology_soa(2, None).bio_temperature is None
    with pytest.raises(ValueError):
        bi.allocate_biology_soa(0, np.float32)
    with pytest.raises(ValueError):
        bi.allocate_biology_soa(3, np.int32)
    with pytest.raises(ValueError):
        bi.allocate_biology_soa(2, np.float64)                  # refused under T1'
    st = B.settings()
    soa.bio_stage[:] = 3
    soa.bio_cause[:] = 1
    soa.bio_age_steps[:] = 7
    soa.bio_stage_steps[:] = 5
    soa.bio_length[:] = 9.0
    soa.bio_out_steps[:] = 4
    soa.bio_temperature[:] = np.float32(12.0)
    bi.release_biology(soa, np.array([1, 4], np.int64), st)
    for q in (1, 4):
        assert soa.bio_stage[q] == 1 and soa.bio_length[q:q + 1].view(np.uint64)[0] == 0
        assert soa.bio_temperature[q:q + 1].view(np.uint32)[0] == 0x7FC00000, "released bio_temperature: float32 NaN bits"
        assert soa.bio_cause[q] == 0 and soa.bio_age_steps[q] == 0 and soa.bio_stage_steps[q] == 0
        assert soa.bio_out_steps[q] == 0
    for q in (0, 2, 3, 5):
        assert soa.bio_stage[q] == 3 and soa.bio_length[q] == 9.0 and soa.bio_age_steps[q] == 7, "other slots touched"
    with pytest.raises(ValueError) as ei:
        bi.release_biology(soa, np.array([2, 6, -1], np.int64), st)
    assert "6" in str(ei.value) and "-1" in str(ei.value)
