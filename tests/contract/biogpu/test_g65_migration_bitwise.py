"""G6.5 cpu_gpu_bitwise, sun table and diel vertical migration (tolerances.yaml P6.G6.5 cpu_gpu_bitwise; MERGE_SPEC v1.82 MB3-MB5,
v1.88 SN1-SN5, DV1-DV7). DRAFT (P6-T2c), not frozen.

CPU twin vs GPU twin of the migration step of B on identical inputs (10^5 larvae x 10 steps per case), bitwise (NaN == NaN), count of
mismatching (larva, step, column) == 0. Feeding larvae (stage 3) migrate (DV1); the other stages are in the population as controls.
Growth, lethal, beaching and mixing are off (neutral settings), so z and bio_age_steps / bio_stage_steps carry the migration.
The SunTable is the host table (`bi.sun_table`), the SAME object for both twins and uploaded bit for bit to the device (SN2);
the GPU twin evaluates SN3's day / night test on the device in astronomical mode.

TEST INPUTS (recorded): dt 1200 s; 10^5 larvae, 5 % at dry-ring elements, stage weights 0 / .05 / .05 / .90; vmax 0.002 m/s (dz_max 2.4 m
per step) and 10 m/s (dz_max 12 km: the target is reached in one step and clipped to [0, H_e], DV5); fixed depths day 10 m / night 30 m;
age classes by 3 and 6 days with day depths 5 / 15 / 25 m and night depths 20 / 35 / 50 m; clock day 06:00-18:00 UTC; astronomical:
zenith 90.833 deg, UTC date 2013-10-01 with the clock origin at that date's midnight (t_date_start 0), runs starting at 10:00 UTC
(local sunrise at Peru's longitudes, steps cross it) and at 22:00 UTC (the run crosses UTC midnight: the table's d + 1 sunrise).
"""
import datetime

import numpy as np
import pytest

import parcels.gpu.bio.interfaces as bi
import _biolib as BL
import _bglib as G

N = 100_000
STEPS = 10
SEED = 20131001
WEIGHTS = (0.0, 0.05, 0.05, 0.90)


def _check(st, seed, **kw):
    assert not G.nan_rule_problems()
    pop = G.make_pop(N, seed, st, stage_weights=WEIGHTS)
    r = G.twin_run(st, pop, STEPS, **kw)
    assert r.total == 0, G.result_message(r)
    a, b = r.initial, r.final
    stage3 = (a.bsoa.bio_stage == 3) & (a.status == G.ALIVE) & (b.status == G.ALIVE)
    moved = int((stage3 & (b.z != a.z)).sum())
    assert moved > 0.3 * int(stage3.sum()), f"only {moved} of {int(stage3.sum())} feeding larvae moved: migration is not exercised"
    return r


@pytest.mark.parametrize("vmax", [0.002, 10.0])
def test_migration_fixed_depths_clock_bitwise(vmax):
    """DV1-DV6, fixed depth pair (day 10 m, night 30 m), clock day / night (day_flag alternating every 3 steps, SN5)."""
    st = BL.settings(seed=SEED, vmax_m_per_s=vmax, migration_depth_by="fixed", day_depth_m=(10.0,), night_depth_m=(30.0,),
                     daynight_mode="clock")
    _check(st, SEED + 10)


def test_migration_age_classes_clock_bitwise():
    """DV2: depth pairs by age class (bounds 3 and 6 days -> steps by the host conversion), clock day / night."""
    st = BL.settings(seed=SEED, vmax_m_per_s=0.002, migration_depth_by="age", migration_age_bounds_days=(3.0, 6.0),
                     day_depth_m=(5.0, 15.0, 25.0), night_depth_m=(20.0, 35.0, 50.0), daynight_mode="clock")
    _check(st, SEED + 11)


@pytest.mark.parametrize("start_hour", [10, 22])
def test_migration_astronomical_sun_table_bitwise(start_hour):
    """SN1-SN3: astronomical day / night from the host SunTable of 2013-10-01 (zenith 90.833 deg); a run starting at 10:00 UTC crosses
    sunrise, one at 22:00 UTC crosses sunset and UTC midnight (the d + 1 row). Twin vs twin bitwise."""
    st = BL.settings(seed=SEED, vmax_m_per_s=0.002, migration_depth_by="fixed", day_depth_m=(10.0,), night_depth_m=(30.0,),
                     daynight_mode="astronomical", sun_zenith_deg=90.833, sunrise_utc_h=None, sunset_utc_h=None)
    sun = bi.sun_table(BL.mesh(), datetime.date(2013, 10, 1), 90.833, 0.0)
    r = _check(st, SEED + 12 + start_hour, sun=sun, t0=start_hour * 3600.0, day_mode="astronomical")
    both = r.n_alive_by_step[0]
    assert both > 0.9 * N
