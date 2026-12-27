"""G6.3 diel vertical migration (tolerances.yaml P6.G6.3 migration_bounds; MERGE_SPEC v1.88 SN3, SN5, DV1-DV6, v1.84 BC1
conversions, v1.83 BS8 (7), v1.85 per-step scalars). DRAFT (P6-T2a2), not frozen.

CPU twin `bio_apply` at the function level with every other process neutral: C1 = C2 = 0 (length constant at 5.0 mm,
stage 3 from the start), lethal none, beaching off, Kc = 0 (no mixing) with the sub-step array 1. Because the walk is off,
z' is compared BITWISE; every z and depth below is on a dyadic grid (a multiple of 2^-10 m) and vmax is a multiple of
2^-10 m/s, so every operation of DV4 is exact and the two readings of RW6's fold of an in-range z agree (contract gap
G-1, see _biolib.py).

TEST INPUTS (recorded): dt 1200 s; deepest full column (H_e about 6 km, from the derived mesh); 100 age classes with
bounds 1 .. 99 days (72 * c steps), day and night depths random on the 2^-10 grid in [0, 1.25 H_e] (so some targets lie
below the floor), per class 200 larvae with random z in [0, H_e]; vmax in {0, 2^-10, 2^-7, 2^-4, 4, 1000} m/s (dz_max
1.17 m ... 1.2e6 m); explicit equality cases z_t == z and z_t - z == +-dz_max; 6 vmax x 20000 larvae x 2 (day, night) =
2.4e5 cases.
"""
from __future__ import annotations

import datetime

import numpy as np
import pytest

import parcels.gpu.bio.interfaces as bi
import parcels.kelp.run.interfaces as ri
import _biolib as B

DT = 1200.0
G = 2.0 ** -10


def _rig(st, z, stage=3, age=0, dt=DT, sun=None, tfill=15.0, column="deep", length=5.0):
    j, i = B.columns()[column]
    n = len(z)
    lv = B.Larvae.in_column(j, i, z, B.make_bsoa(n, stage=stage, length=length, age=age))
    field = B.empty_temp_field()
    B.set_column_temp(field, j, i, np.full(field.shape[0], tfill))
    run = B.Run(st, dt, lv, tracer=bi.RecordTracer(0, field), sun=sun)
    return j, i, lv, run


def _neutral(**over):
    base = dict(growth_c1_mm_per_day=0.0, growth_c2_mm_per_day_per_degc=0.0, length_init_mm=1.0, length_hatch_mm=2.0,
                length_feeding_mm=3.0)
    base.update(over)
    return B.settings(**base)


def test_dv4_dv5_dv6_random_cases_no_overshoot_and_bounds(record_property):
    """P6.G6.3 migration_bounds (exact): 2.4e5 random cases (z, z_t, vmax, day / night): z' between z and z_t inclusive,
    abs(z' - z) <= dz_max, z' == z_t bitwise whenever abs(z_t - z) <= dz_max, 0 <= z' <= H_e (DV5), z' == z when z_t > H_e
    (DV3), vmax 0 -> z' == z (DV6), huge vmax -> z' == z_t (DV6); z' bitwise equal to the DV4 reference."""
    assert B.entry_is_exact("migration_bounds")
    rng = np.random.default_rng(6205)
    j, i = B.columns()["deep"]
    H = float(B.column_depth(j, i))
    ncls, per = 100, 200
    cls = np.repeat(np.arange(ncls), per)
    grid_h = int(np.floor(H / G))
    bounds_days = tuple(float(k) for k in range(1, ncls))                  # 1 .. 99 days -> 72 * k steps at 1200 s
    n_cases = 0
    for vmax in (0.0, 2.0 ** -10, 2.0 ** -7, 2.0 ** -4, 4.0, 1000.0):
        dzmax = vmax * DT
        tab_day = rng.integers(0, int(1.25 * grid_h), ncls) * G
        tab_night = rng.integers(0, int(1.25 * grid_h), ncls) * G
        tab_day[:4] = (0.0, grid_h * G, grid_h * G + 1.0, 100.0)
        z = rng.integers(0, grid_h + 1, ncls * per) * G
        zt_day, zt_night = tab_day[cls], tab_night[cls]
        # explicit cases: first larva of each class at z == z_t, second at z_t - dz_max, third at z_t + dz_max (clipped)
        hmax = grid_h * G
        first = np.arange(ncls) * per
        z[first] = np.clip(tab_day, 0.0, hmax)
        z[first + 1] = np.clip(tab_day - dzmax, 0.0, hmax)
        z[first + 2] = np.clip(tab_day + dzmax, 0.0, hmax)
        zt_day = tab_day[cls]
        age = (72 * cls + 4).astype(np.int32)                              # age after the increment = 72 c + 5: class c
        for flag, zt_all in ((1, zt_day), (0, zt_night)):
            st = _neutral(migration_depth_by="age", migration_age_bounds_days=bounds_days,
                          day_depth_m=tuple(float(x) for x in tab_day), night_depth_m=tuple(float(x) for x in tab_night),
                          vmax_m_per_s=vmax)
            jj, ii, lv, run = _rig(st, z, age=age)
            assert run.constants.migration_mode == 1 and list(run.constants.migration_bounds_steps[:3]) == [72, 144, 216]
            assert B.same_bits(np.float64(run.constants.dz_max_m), np.float64(dzmax))
            z_out = run.step(0, day_flag=flag).copy()
            zt = zt_all
            d = zt - z
            ref = np.where(zt > H, z, np.where(np.abs(d) <= dzmax, zt, np.where(zt > z, z + dzmax, z - dzmax)))
            assert B.same_bits(z_out, ref), f"vmax {vmax} flag {flag}: {int(np.count_nonzero(z_out != ref))} mismatches"
            feasible = zt <= H
            lo, hi = np.minimum(z, zt), np.maximum(z, zt)
            assert (z_out[feasible] >= lo[feasible]).all() and (z_out[feasible] <= hi[feasible]).all(), "overshoot"
            assert (np.abs(z_out - z) <= dzmax).all()
            assert (z_out[feasible & (np.abs(d) <= dzmax)] == zt[feasible & (np.abs(d) <= dzmax)]).all()
            assert (z_out >= 0.0).all() and (z_out <= H).all(), "DV5"
            assert (z_out[~feasible] == z[~feasible]).all(), "DV3: below the floor the larva does not swim"
            if vmax == 0.0:
                assert B.same_bits(z_out, z), "DV6: vmax 0 leaves z unchanged"
            if vmax == 1000.0:
                assert (z_out[feasible] == zt[feasible]).all(), "DV6: huge vmax moves to the target"
            n_cases += len(z)
    record_property("cases", n_cases)


def test_dv1_only_feeding_larvae_migrate():
    """DV1: stages 1 and 2 are passive (z bitwise unchanged although day target 10 m, vmax huge), stage 3 moves to the
    target (z on the dyadic grid).

    The start lengths match the start stages (hatch 2.0 mm, feeding 3.0 mm): GR4 sets the stage from the length in the
    step, BS8 (6), before migration, BS8 (7)."""
    st = _neutral(day_depth_m=(10.0,), night_depth_m=(30.0,), vmax_m_per_s=1000.0)
    z = np.array([200.0, 200.0, 200.0])
    j, i, lv, run = _rig(st, z, stage=np.array([1, 2, 3]), length=np.array([1.0, 2.5, 5.0]))
    zo = run.step(0, day_flag=1)
    assert list(zo) == [200.0, 200.0, 10.0]


def test_dv2_age_classes_switch_at_the_bound_with_the_age_after_the_increment():
    """DV2: migration_depth_by "age", bounds [2 d] (144 steps at 1200 s), day depths (10, 30), night (5, 15), vmax huge:
    a larva with age 143 after the step's increment uses class 0, one with 144 class 1; day and night tables are separate."""
    st = _neutral(migration_depth_by="age", migration_age_bounds_days=(2.0,), day_depth_m=(10.0, 30.0),
                  night_depth_m=(5.0, 15.0), vmax_m_per_s=1000.0)
    z = np.full(2, 200.0)
    age = np.array([142, 143], np.int32)                  # -> 143 (class 0) and 144 (class 1) after the increment
    for flag, want in ((1, [10.0, 30.0]), (0, [5.0, 15.0])):
        j, i, lv, run = _rig(st, z, age=age)
        assert list(run.constants.migration_bounds_steps) == [144]
        assert list(run.step(0, day_flag=flag)) == want, f"day_flag {flag}"


def test_dv3_target_below_the_floor_leaves_z_and_target_at_the_floor_is_allowed():
    """DV3: H_e is the TRUE floor (partial bottom cell included). In the thin column (H about 25 m) a day target of H + 25
    leaves z bitwise unchanged; a target of exactly H_e is allowed (z' == H_e bitwise when within dz_max)."""
    j, i = B.columns()["thin"]
    H = float(B.column_depth(j, i))
    assert 5.0 < H < 80.0
    z = np.array([4.0, 8.0])
    st = _neutral(day_depth_m=(H + 25.0,), night_depth_m=(H,), vmax_m_per_s=1000.0)
    jj, ii, lv, run = _rig(st, z, column="thin")
    zo = run.step(0, day_flag=1)
    assert B.same_bits(zo, z)
    jj, ii, lv, run = _rig(st, z, column="thin")
    zo = run.step(0, day_flag=0)
    assert list(zo) == [H, H]


def _sun_table_for(j, i, sr1, ss1):
    m = B.mesh()
    shape = (3,) + m.nlev.shape
    sr, ss = np.full(shape, np.nan), np.full(shape, np.nan)
    for k in range(3):
        sr[k, j, i] = sr1 + (k - 1) * 86400.0
        ss[k, j, i] = ss1 + (k - 1) * 86400.0
    return bi.SunTable(datetime.date(2013, 10, 1), sr, ss)


def test_sn3_is_day_is_an_or_over_the_three_solar_days_with_half_open_intervals():
    """SN3: is_day(t_end, e) = OR over k of (sr_k <= t_end < ss_k) with float64 compares: t_end == sr exactly: day;
    t_end == ss exactly: night. Cell with sunrise 70000 s and sunset 120000 s (a west-of-Greenwich day that crosses UTC
    midnight): t_end 3000 s is day through the previous solar day (k = d - 1), 40000 s night, 69999 s night, 70000 s day,
    90000 s day, 119999 s day, 120000 s night. Day target 10 m, night target 30 m, vmax huge, start z 200 m."""
    j, i = B.columns()["deep"]
    sun = _sun_table_for(j, i, 70000.0, 120000.0)
    cases = [(3000.0, 10.0), (40000.0, 30.0), (69999.0, 30.0), (70000.0, 10.0), (90000.0, 10.0), (119999.0, 10.0),
             (120000.0, 30.0)]
    st = _neutral(daynight_mode="astronomical", sun_zenith_deg=90.833, sunrise_utc_h=None, sunset_utc_h=None,
                  day_depth_m=(10.0,), night_depth_m=(30.0,), vmax_m_per_s=1000.0)
    for t_end, want in cases:
        jj, ii, lv, run = _rig(st, np.array([200.0]), sun=sun)
        z = run.step(0, t0=t_end - DT, day_flag=-1)
        assert z[0] == want, f"t_end {t_end}: z {z[0]}, expected {want}"


def test_sn3_dry_cell_nan_sun_values_mean_night():
    """SN2 / SN3: a NaN table entry gives false compares: night. (A dry element has H_e = 0, so no motion results; the
    rule is checked on a wet cell whose table entry is NaN.)"""
    j, i = B.columns()["deep"]
    m = B.mesh()
    shape = (3,) + m.nlev.shape
    sun = bi.SunTable(datetime.date(2013, 10, 1), np.full(shape, np.nan), np.full(shape, np.nan))
    st = _neutral(daynight_mode="astronomical", sun_zenith_deg=90.833, sunrise_utc_h=None, sunset_utc_h=None,
                  day_depth_m=(10.0,), night_depth_m=(30.0,), vmax_m_per_s=1000.0)
    jj, ii, lv, run = _rig(st, np.array([200.0]), sun=sun)
    assert run.step(0, t0=40000.0, day_flag=-1)[0] == 30.0


@pytest.mark.parametrize("sunrise,sunset", [(6.0, 18.0), (22.0, 4.0)])
def test_sn5_clock_mode_day_flag_by_hour_utc(sunrise, sunset):
    """SN5: clock mode day_flag = 1 iff sunrise <= hour_utc(t_end) < sunset (sunrise < sunset) or NOT (sunset <= hour <
    sunrise) across midnight, hour_utc = ((t_end + origin offset) mod 86400) / 3600 in Python float; astronomical mode
    gives -1; t_end = t + dt, step_i passed through; ValueError if dt differs from constants.dt_s (BS4). Origin offset
    43200 s (clock origin at 12:00 UTC)."""
    st = _neutral(daynight_mode="clock", sunrise_utc_h=sunrise, sunset_utc_h=sunset)
    c = bi.biology_constants(st, DT)
    offset = 43200.0
    t_a, t_b = 0.0, 86400.0
    for q in range(0, 2 * 86400 // 900):
        t = q * 900.0
        br = ri.TimeBracket(idx_a=0, idx_b=1, t_a=t_a, t_b=t_b, t_wrapped=t)
        sc = bi.bio_step_scalars(br, t, DT, q, c, st, offset)
        t_end = t + DT
        hour = ((t_end + offset) % 86400.0) / 3600.0
        day = (sunrise <= hour < sunset) if sunrise < sunset else (not (sunset <= hour < sunrise))
        assert sc.day_flag == (1 if day else 0), f"t {t}: hour {hour}"
        assert sc.t_end == t_end and sc.step_i == q
    sta = _neutral(daynight_mode="astronomical", sun_zenith_deg=90.833, sunrise_utc_h=None, sunset_utc_h=None)
    ca = bi.biology_constants(sta, DT)
    sc = bi.bio_step_scalars(ri.TimeBracket(0, 1, 0.0, 86400.0, 100.0), 100.0, DT, 3, ca, sta, offset)
    assert sc.day_flag == -1
    with pytest.raises(ValueError):
        bi.bio_step_scalars(ri.TimeBracket(0, 1, 0.0, 86400.0, 100.0), 100.0, 600.0, 3, c, st, offset)
