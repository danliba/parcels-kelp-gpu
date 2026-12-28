"""G6.6 biology_config (tolerances.yaml P6.G6.6 biology_config: exact; MERGE_SPEC v1.84 BC1, BC2, BC3, v1.83 BS14 (7)).
DRAFT (P6-T2b), not frozen.

Function level (`resolve_biology_table`, `biology_constants`, `biology_settings_json`), the run-config resolver
(`resolve_run_config`, `load_run_config`) and the run path (the C6 INFO line and BC2's stock-path read-only check).

TEST INPUTS (recorded; the contract holds no biology number): the valid table is `_biolib.bio_table()` (BASE_SETTINGS:
lengths 1.0 / 2.5 / 4.5 mm, C1 0.1, C2 0.02, T_thres 10, no lethal limit, D 0 h, depths 10 / 30 m, clock mode 6 h / 18 h UTC,
constant Kz 0, sub-step constants 1.0 / 0.5 / 64); the astronomical zenith 90.833 degrees; dt 1200 s (and -1200, 600 for
the conversions); the refusal values below.

WHICH TESTS CAN PASS ON TODAY'S CODE: none. The stock-path cases that must stay silent (BS14 (7)) are in ONE test
together with the refused case (a case that already passes today cannot be a separate test: every bio test must fail on
the stubs).
"""
from __future__ import annotations

import json
import logging
import math
import os
import sys
import threading

import numpy as np
import pytest

import p2lib
import parcels
import parcels.gpu.bio.interfaces as bi
import parcels.kelp.run.interfaces as ri
import _biolib as B

INF = math.inf
BC1 = "MERGE_SPEC v1.84 BC1"
BC2 = "MERGE_SPEC v1.84 BC2"
ENV = B.RUN_CONFIG_ENV
MISSING = object()

# BC1's table, copied here as an independent list (31 keys, the table's order)
BC1_KEYS = (
    "seed", "temperature_file", "temperature_variable", "length_hatch_mm", "length_feeding_mm",
    "egg_duration_a", "egg_duration_b_per_degc", "egg_duration_c", "egg_duration_d", "egg_duration_i",
    "growth_c1_mm_per_day", "growth_c2_mm_per_day_per_degc", "growth_t_thres_degc", "lethal_class_by",
    "lethal_class_bounds", "lethal_cold_degc", "lethal_warm_degc", "lethal_exposure_hours", "beaching",
    "migration_depth_by", "migration_age_bounds_days", "day_depth_m", "night_depth_m", "vmax_m_per_s", "daynight_mode",
    "sun_zenith_deg", "sunrise_utc_h", "sunset_utc_h", "kz_source", "kz_constant_m2_per_s", "kz_file", "kz_variable",
    "kz_substep_c_curv", "kz_substep_c_jump", "kz_substep_max")


def _bio(cfg):
    return getattr(cfg, "biology", MISSING)


def _refused(table, key, value=MISSING, row=BC1):
    """resolve_biology_table(table) raises ValueError naming `key` (and the value and `row` when given)."""
    with pytest.raises(ValueError) as ei:
        bi.resolve_biology_table(table)
    msg = str(ei.value)
    assert key in msg, f"the message must name {key!r}: {msg}"
    if value is not MISSING:
        assert str(value) in msg, f"the message must name the value {value!r}: {msg}"
    if row:
        assert row in msg, f"the message must name {row!r}: {msg}"
    return msg


# ------------------------------------------------------------------------------------------------- BC1: keys and defaults
def test_bc1_key_list_and_a_valid_table_resolves_to_the_settings():
    """BC1: BIOLOGY_KEYS is the 31 keys of the table in order; the valid table resolves to the settings; a full table in
    the other modes (age classes, age migration, astronomical day / night, Kz file) resolves with every field set."""
    assert tuple(bi.BIOLOGY_KEYS) == BC1_KEYS
    assert set(B.bio_table()) <= set(BC1_KEYS)
    assert bi.resolve_biology_table(B.bio_table()) == B.settings(temperature_file=B.w10_temperature_file())
    full = B.bio_table(lethal_class_by="age", lethal_class_bounds=[3.0, 9.0], lethal_cold_degc=[-INF, 5.0, 8.0],
                       lethal_warm_degc=[INF, 30.0, 28.0], lethal_exposure_hours=6.0, beaching=True,
                       migration_depth_by="age", migration_age_bounds_days=[2.0, 5.0], day_depth_m=[5.0, 15.0, 25.0],
                       night_depth_m=[1.0, 2.0, 3.0], vmax_m_per_s=0.01, daynight_mode="astronomical",
                       sun_zenith_deg=90.833, sunrise_utc_h=None, sunset_utc_h=None, kz_source="file",
                       kz_constant_m2_per_s=None, kz_file="/no/such/kz.nc", kz_variable="votkeavt")
    st = bi.resolve_biology_table(full)
    assert st == B.settings(
        temperature_file=B.w10_temperature_file(), lethal_class_by="age", lethal_class_bounds=B.tup(3.0, 9.0),
        lethal_cold_degc=(-INF, 5.0, 8.0), lethal_warm_degc=(INF, 30.0, 28.0), lethal_exposure_hours=6.0, beaching=True,
        migration_depth_by="age", migration_age_bounds_days=B.tup(2.0, 5.0), day_depth_m=B.tup(5.0, 15.0, 25.0),
        night_depth_m=B.tup(1.0, 2.0, 3.0), vmax_m_per_s=0.01, daynight_mode="astronomical", sun_zenith_deg=90.833,
        sunrise_utc_h=None, sunset_utc_h=None, kz_source="file", kz_constant_m2_per_s=None, kz_file="/no/such/kz.nc",
        kz_variable="votkeavt")


def test_bc1_defaults_of_the_four_enum_keys_and_nothing_else():
    """BC1: lethal_class_by "none", migration_depth_by "fixed", daynight_mode "astronomical", kz_source "constant" when
    absent; their dependent keys then follow those modes (astronomical needs sun_zenith_deg; constant needs kz_constant)."""
    t = B.bio_table(daynight_mode=None, sunrise_utc_h=None, sunset_utc_h=None, sun_zenith_deg=90.833)
    for k in B.DEFAULTED_KEYS:
        t.pop(k, None)
    st = bi.resolve_biology_table(t)
    assert (st.lethal_class_by, st.migration_depth_by, st.daynight_mode, st.kz_source) == ("none", "fixed", "astronomical",
                                                                                          "constant")
    assert st.sun_zenith_deg == 90.833 and st.sunrise_utc_h is None and st.sunset_utc_h is None
    assert st.kz_file is None and st.kz_variable is None and st.lethal_class_bounds == () and st.migration_age_bounds_days == ()


REQUIRED = ("seed", "temperature_file", "temperature_variable", "length_hatch_mm", "length_feeding_mm",
    "egg_duration_a", "egg_duration_b_per_degc", "egg_duration_c", "egg_duration_d", "egg_duration_i",
            "growth_c1_mm_per_day", "growth_c2_mm_per_day_per_degc", "growth_t_thres_degc", "lethal_cold_degc",
            "lethal_warm_degc", "lethal_exposure_hours", "beaching", "day_depth_m", "night_depth_m", "vmax_m_per_s",
            "sunrise_utc_h", "sunset_utc_h", "kz_constant_m2_per_s", "kz_substep_c_curv", "kz_substep_c_jump",
            "kz_substep_max")


@pytest.mark.parametrize("key", REQUIRED)
def test_bc1_a_missing_required_key_is_refused_naming_it(key):
    """BC1: every key is required unless the table names a default (there is no default for any biology number)."""
    t = B.bio_table()
    assert key in t, f"test input: {key} is part of the valid table"
    del t[key]
    _refused(t, key, row=None)


def test_bc3_unknown_key_is_refused_naming_it():
    """BC3 / C2: `lenght_hatch_mm` (the contract's own example), another unknown key, and the
    removed `length_init_mm` (D-308)."""
    for bad in ("lenght_hatch_mm", "growth_c3", "length_init_mm"):
        _refused(B.bio_table(**{bad: 1.0}), bad, row=None)


# ------------------------------------------------------------------------------------------------- BC1 validity forms
_CASES = [
    # (id, overrides, key named, value named)
    ("seed_negative", dict(seed=-1), "seed", -1),
    ("seed_2_64", dict(seed=2 ** 64), "seed", 2 ** 64),
    ("seed_float", dict(seed=1.5), "seed", 1.5),
    ("temperature_variable_empty", dict(temperature_variable=""), "temperature_variable", ""),
    ("egg_a_zero", dict(egg_duration_a=0.0), "egg_duration_a", 0.0),
    ("egg_a_negative", dict(egg_duration_a=-1.0), "egg_duration_a", -1.0),
    ("egg_a_inf", dict(egg_duration_a=INF), "egg_duration_a", "inf"),
    ("egg_b_above_1", dict(egg_duration_b_per_degc=1.5), "egg_duration_b_per_degc", 1.5),
    ("egg_b_below_minus_1", dict(egg_duration_b_per_degc=-1.5), "egg_duration_b_per_degc", -1.5),
    ("egg_b_nan", dict(egg_duration_b_per_degc=float("nan")), "egg_duration_b_per_degc", "nan"),
    ("egg_c_inf", dict(egg_duration_c=INF), "egg_duration_c", "inf"),
    ("egg_d_nan", dict(egg_duration_d=float("nan")), "egg_duration_d", "nan"),
    ("egg_i_zero", dict(egg_duration_i=0.0), "egg_duration_i", 0.0),
    ("egg_i_inf", dict(egg_duration_i=INF), "egg_duration_i", "inf"),
    ("hatch_zero", dict(length_hatch_mm=0.0), "length_hatch_mm", 0.0),
    ("hatch_negative", dict(length_hatch_mm=-0.5), "length_hatch_mm", -0.5),
    ("hatch_above_feeding", dict(length_hatch_mm=5.0), "length_hatch_mm", 5.0),
    ("hatch_inf", dict(length_hatch_mm=INF), "length_hatch_mm", "inf"),
    ("feeding_below_hatch", dict(length_feeding_mm=2.0), "length_feeding_mm", 2.0),
    ("feeding_inf", dict(length_feeding_mm=INF), "length_feeding_mm", "inf"),
    ("c1_inf", dict(growth_c1_mm_per_day=INF), "growth_c1_mm_per_day", "inf"),
    ("c1_nan", dict(growth_c1_mm_per_day=float("nan")), "growth_c1_mm_per_day", "nan"),
    ("c2_negative", dict(growth_c2_mm_per_day_per_degc=-0.01), "growth_c2_mm_per_day_per_degc", -0.01),
    ("c2_inf", dict(growth_c2_mm_per_day_per_degc=INF), "growth_c2_mm_per_day_per_degc", "inf"),
    ("tthres_inf", dict(growth_t_thres_degc=INF), "growth_t_thres_degc", "inf"),
    ("class_by_unknown", dict(lethal_class_by="weekly"), "lethal_class_by", "weekly"),
    ("bounds_not_increasing", dict(lethal_class_by="age", lethal_class_bounds=[5.0, 5.0], lethal_cold_degc=[-INF] * 3,
                                   lethal_warm_degc=[INF] * 3), "lethal_class_bounds", [5.0, 5.0]),
    ("bounds_decreasing", dict(lethal_class_by="length", lethal_class_bounds=[3.0, 2.0], lethal_cold_degc=[-INF] * 3,
                               lethal_warm_degc=[INF] * 3), "lethal_class_bounds", [3.0, 2.0]),
    ("bounds_inf", dict(lethal_class_by="age", lethal_class_bounds=[INF], lethal_cold_degc=[-INF] * 2,
                        lethal_warm_degc=[INF] * 2), "lethal_class_bounds", "inf"),
    ("bounds_count_not_n_minus_1", dict(lethal_class_by="age", lethal_class_bounds=[2.0, 4.0], lethal_cold_degc=[-INF] * 2,
                                        lethal_warm_degc=[INF] * 2), "lethal_class_bounds", [2.0, 4.0]),
    ("bounds_with_class_none", dict(lethal_class_by="none", lethal_class_bounds=[2.0]), "lethal_class_bounds", [2.0]),
    ("bounds_absent_with_age", dict(lethal_class_by="age", lethal_cold_degc=[-INF] * 2, lethal_warm_degc=[INF] * 2),
     "lethal_class_bounds", MISSING),
    ("cold_ge_warm", dict(lethal_cold_degc=20.0, lethal_warm_degc=10.0), "lethal_cold_degc", 20.0),
    ("cold_plus_inf", dict(lethal_cold_degc=INF), "lethal_cold_degc", "inf"),
    ("warm_minus_inf", dict(lethal_warm_degc=-INF), "lethal_warm_degc", "-inf"),
    ("cold_nan", dict(lethal_cold_degc=float("nan")), "lethal_cold_degc", "nan"),
    ("cold_list_wrong_n", dict(lethal_cold_degc=[-INF, 5.0]), "lethal_cold_degc", [-INF, 5.0]),
    ("exposure_negative", dict(lethal_exposure_hours=-1.0), "lethal_exposure_hours", -1.0),
    ("exposure_inf", dict(lethal_exposure_hours=INF), "lethal_exposure_hours", "inf"),
    ("beaching_string", dict(beaching="yes"), "beaching", "yes"),
    ("beaching_int", dict(beaching=1), "beaching", 1),
    ("migration_by_unknown", dict(migration_depth_by="moon"), "migration_depth_by", "moon"),
    ("migration_bounds_decreasing", dict(migration_depth_by="age", migration_age_bounds_days=[4.0, 2.0],
                                         day_depth_m=[1.0] * 3, night_depth_m=[2.0] * 3), "migration_age_bounds_days", [4.0, 2.0]),
    ("migration_bounds_negative", dict(migration_depth_by="age", migration_age_bounds_days=[-1.0], day_depth_m=[1.0] * 2,
                                       night_depth_m=[2.0] * 2), "migration_age_bounds_days", [-1.0]),
    ("migration_bounds_count", dict(migration_depth_by="age", migration_age_bounds_days=[1.0, 2.0],
                                    day_depth_m=[1.0] * 2, night_depth_m=[2.0] * 2), "migration_age_bounds_days", [1.0, 2.0]),
    ("migration_bounds_with_fixed", dict(migration_age_bounds_days=[1.0]), "migration_age_bounds_days", [1.0]),
    ("migration_bounds_absent_with_age", dict(migration_depth_by="age", day_depth_m=[1.0] * 2, night_depth_m=[2.0] * 2),
     "migration_age_bounds_days", MISSING),
    ("day_depth_negative", dict(day_depth_m=-5.0), "day_depth_m", -5.0),
    ("night_depth_inf", dict(night_depth_m=INF), "night_depth_m", "inf"),
    ("night_depth_wrong_n", dict(night_depth_m=[1.0, 2.0]), "night_depth_m", [1.0, 2.0]),
    ("vmax_negative", dict(vmax_m_per_s=-0.1), "vmax_m_per_s", -0.1),
    ("vmax_inf", dict(vmax_m_per_s=INF), "vmax_m_per_s", "inf"),
    ("daynight_unknown", dict(daynight_mode="solar"), "daynight_mode", "solar"),
    ("zenith_89", dict(daynight_mode="astronomical", sun_zenith_deg=89.0, sunrise_utc_h=None, sunset_utc_h=None),
     "sun_zenith_deg", 89.0),
    ("zenith_180", dict(daynight_mode="astronomical", sun_zenith_deg=180.0, sunrise_utc_h=None, sunset_utc_h=None),
     "sun_zenith_deg", 180.0),
    ("zenith_nan", dict(daynight_mode="astronomical", sun_zenith_deg=float("nan"), sunrise_utc_h=None, sunset_utc_h=None),
     "sun_zenith_deg", "nan"),
    ("zenith_missing_astronomical", dict(daynight_mode="astronomical", sunrise_utc_h=None, sunset_utc_h=None),
     "sun_zenith_deg", MISSING),
    ("sunrise_24", dict(sunrise_utc_h=24.0), "sunrise_utc_h", 24.0),
    ("sunset_negative", dict(sunset_utc_h=-1.0), "sunset_utc_h", -1.0),
    ("sunrise_equals_sunset", dict(sunrise_utc_h=6.0, sunset_utc_h=6.0), "sunrise_utc_h", 6.0),
    ("sunrise_missing_clock", dict(sunrise_utc_h=None), "sunrise_utc_h", MISSING),
    ("kz_source_unknown", dict(kz_source="table"), "kz_source", "table"),
    ("kz_constant_negative", dict(kz_constant_m2_per_s=-1.0), "kz_constant_m2_per_s", -1.0),
    ("kz_constant_inf", dict(kz_constant_m2_per_s=INF), "kz_constant_m2_per_s", "inf"),
    ("kz_constant_missing", dict(kz_constant_m2_per_s=None), "kz_constant_m2_per_s", MISSING),
    ("kz_file_with_constant", dict(kz_file="/no/such/kz.nc"), "kz_file", "/no/such/kz.nc"),
    ("kz_variable_with_constant", dict(kz_variable="votkeavt"), "kz_variable", "votkeavt"),
    ("kz_file_mode_without_file", dict(kz_source="file", kz_constant_m2_per_s=None, kz_variable="votkeavt"), "kz_file", MISSING),
    ("kz_file_mode_without_variable", dict(kz_source="file", kz_constant_m2_per_s=None, kz_file="/no/such/kz.nc"),
     "kz_variable", MISSING),
    ("kz_constant_in_file_mode", dict(kz_source="file", kz_file="/no/such/kz.nc", kz_variable="votkeavt"),
     "kz_constant_m2_per_s", 0.0),
    ("curv_zero", dict(kz_substep_c_curv=0.0), "kz_substep_c_curv", 0.0),
    ("jump_negative", dict(kz_substep_c_jump=-0.5), "kz_substep_c_jump", -0.5),
    ("jump_nan", dict(kz_substep_c_jump=float("nan")), "kz_substep_c_jump", "nan"),
    ("max_zero", dict(kz_substep_max=0), "kz_substep_max", 0),
    ("max_float", dict(kz_substep_max=2.5), "kz_substep_max", 2.5),
]
# the "name the value" part is for forms the contract states ("naming the key, the value and MERGE_SPEC v1.84 BC1"); a case
# whose value is the absence of a key (MISSING) or a mode / dependency refusal (BC3 names the key only) checks the key
_MODE_CASES = {"bounds_with_class_none", "bounds_absent_with_age", "migration_bounds_with_fixed",
               "migration_bounds_absent_with_age", "zenith_missing_astronomical", "sunrise_missing_clock",
               "kz_constant_missing", "kz_file_with_constant", "kz_variable_with_constant", "kz_file_mode_without_file",
               "kz_file_mode_without_variable", "kz_constant_in_file_mode"}


@pytest.mark.parametrize("case", _CASES, ids=[c[0] for c in _CASES])
def test_bc1_each_validity_form_has_a_refusal_naming_the_key(case):
    """BC1 / BC3: a value outside its validity form -> ValueError naming the key, the value and "MERGE_SPEC v1.84 BC1";
    a key that only the other mode uses (or a required one missing for the mode) -> ValueError naming the key.
    Raised before any file is opened (every file named here does not exist)."""
    name, over, key, value = case
    table = B.bio_table(**over)
    if name in _MODE_CASES:
        _refused(table, key, row=None)
    else:
        _refused(table, key, value, BC1)


def test_bc1_refusal_precedes_any_file_access():
    """BC1 / BC3: the table is validated before any file is opened: a bad value is the refusal even when the files
    (temperature_file, kz_file) do not exist; a good table with non-existing files resolves (existence is K3's, TS1)."""
    t = B.bio_table(temperature_file="/no/such/dir/T.nc", egg_duration_a=-1.0)
    _refused(t, "egg_duration_a", -1.0)
    ok = bi.resolve_biology_table(B.bio_table(temperature_file="/no/such/dir/T.nc"))
    assert ok.temperature_file == "/no/such/dir/T.nc"


# ------------------------------------------------------------------------------------------------- BC1 conversions
def test_bc1_conversions_to_steps_on_the_host():
    """BC1: a duration of a days is ceil(a*86400/abs(dt)) steps; D hours is D_steps = ceil(D*3600/abs(dt)) (D = 0 -> 0);
    dt_days = abs(dt)/86400 (GR2); dz_max = rn(vmax*abs(dt)) (DV4); class and migration bounds in steps; the enum modes
    as integers; dt signed kept. Python float then int, the reference computed here."""
    st = B.settings(lethal_class_by="age", lethal_class_bounds=B.tup(1.5, 2.2), lethal_cold_degc=(-INF, 5.0, 6.0),
                    lethal_warm_degc=(INF, 30.0, 31.0), lethal_exposure_hours=2.5, migration_depth_by="age",
                    migration_age_bounds_days=B.tup(0.3, 1.0), day_depth_m=B.tup(5.0, 15.0, 25.0),
                    night_depth_m=B.tup(1.0, 2.0, 3.0), vmax_m_per_s=0.003, daynight_mode="clock",
                    kz_constant_m2_per_s=0.25, seed=7)
    for dt in (1200.0, -1200.0, 600.0, 5400.0):
        c = bi.biology_constants(st, dt)
        a = abs(dt)
        assert c.dt_s == dt and c.abs_dt_s == a and c.dt_days == a / 86400.0
        assert c.d_steps == int(math.ceil(2.5 * 3600 / a)) and isinstance(c.d_steps, int)
        assert c.dz_max_m == 0.003 * a
        assert [int(x) for x in c.lethal_bounds] == [int(math.ceil(b * 86400 / a)) for b in (1.5, 2.2)]
        assert [int(x) for x in c.migration_bounds_steps] == [int(math.ceil(b * 86400 / a)) for b in (0.3, 1.0)]
        assert (c.lethal_class_mode, c.migration_mode, c.daynight_mode, c.kz_mode) == (1, 1, 1, 0)
        assert c.kz_constant == 0.25 and c.seed == 7 and c.beaching is False
        assert list(c.lethal_cold) == [-INF, 5.0, 6.0] and list(c.lethal_warm) == [INF, 30.0, 31.0]
        assert list(c.day_depth_m) == [5.0, 15.0, 25.0] and list(c.night_depth_m) == [1.0, 2.0, 3.0]
        assert c.length_hatch_mm == 2.5 and c.length_feeding_mm == 4.5
    z = bi.biology_constants(B.settings(lethal_exposure_hours=0.0), 1200.0)
    assert z.d_steps == 0 and z.lethal_class_mode == 0 and z.migration_mode == 0 and z.daynight_mode == 1
    ln = bi.biology_constants(B.settings(lethal_class_by="length", lethal_class_bounds=B.tup(2.5),
                                         lethal_cold_degc=(-INF, 1.0), lethal_warm_degc=(INF, 40.0)), 1200.0)
    assert ln.lethal_class_mode == 2 and list(ln.lethal_bounds) == [2.5], "length bounds stay in mm"


def test_bc1_dt_and_d_steps_refusals():
    """biology_constants: dt not a non-zero integer value -> ValueError; D_steps > 65535 (uint16 counter, LT2) -> ValueError
    naming lethal_exposure_hours (65535 steps is accepted)."""
    st = B.settings()
    for bad in (0.0, 1200.5, float("nan")):
        with pytest.raises(ValueError):
            bi.biology_constants(st, bad)
    ok = bi.biology_constants(B.settings(lethal_exposure_hours=65535 * 1200.0 / 3600.0), 1200.0)
    assert ok.d_steps == 65535
    with pytest.raises(ValueError) as ei:
        bi.biology_constants(B.settings(lethal_exposure_hours=65536 * 1200.0 / 3600.0), 1200.0)
    assert "lethal_exposure_hours" in str(ei.value)


# ------------------------------------------------------------------------------------------------- BC3: record
def test_bc3_settings_json_is_canonical_and_equal_settings_give_equal_text():
    """BC3 / BO4: biology_settings_json: one line of JSON, keys sorted, only BC1 keys, scalar values as in the table,
    equal settings -> equal strings, a changed value -> another string."""
    a = bi.resolve_biology_table(B.bio_table())
    b = bi.resolve_biology_table(B.bio_table())
    s = bi.biology_settings_json(a)
    assert s == bi.biology_settings_json(b) and "\n" not in s
    d = json.loads(s)
    assert list(d) == sorted(d) and set(d) <= set(BC1_KEYS) and {"seed", "temperature_file", "beaching"} <= set(d)
    assert d["seed"] == 20131001 and d["beaching"] is False and d["temperature_variable"] == "votemper"
    assert d["length_hatch_mm"] == 2.5
    assert "kz_file" not in d and "sun_zenith_deg" not in d, "keys of the unused mode are not in the record"
    other = bi.resolve_biology_table(B.bio_table(seed=1))
    assert bi.biology_settings_json(other) != s


# ------------------------------------------------------------------------------------------------- BC2: run config
def _cfg_file(tmp_path, name="c.toml", biology=MISSING, **top):
    return B.write_run_config(tmp_path / name, biology=None if biology is MISSING else biology, **top)


def test_bc2_load_run_config_resolves_the_table_and_the_other_cases_give_no_biology(tmp_path):
    """BC2: case 2 (a file named by PARCELS_KELP_CONFIG) with [biology] -> KelpRunConfig.biology == resolve_biology_table
    of it; no table -> None (biology off); cases 1 (unset, with PARCELS_KELP_MESH) and 3 (empty) never give biology."""
    p2lib.need(p2lib.PERU_MESH, what="derived mesh")
    table = B.bio_table()
    on = ri.load_run_config(environ={ENV: str(_cfg_file(tmp_path, "on.toml", biology=table))})
    assert _bio(on) == bi.resolve_biology_table(table)
    off = ri.load_run_config(environ={ENV: str(_cfg_file(tmp_path, "off.toml"))})
    assert _bio(off) is None
    unset = ri.load_run_config(environ={"PARCELS_KELP_MESH": str(p2lib.PERU_MESH)})
    assert _bio(unset) is None
    with pytest.raises(ValueError) as ei:
        ri.load_run_config(environ={ENV: ""})
    assert ENV in str(ei.value)
    for field in ("w_source", "w_surface"):
        assert getattr(on, field) == getattr(off, field), "biology changes no other resolved key"


def test_bc2_resolve_run_config_accepts_the_biology_key_and_refuses_a_non_table():
    """BC2 / IF5 (3): resolve_run_config({.., "biology": table}) stores the resolved settings; a value that is not a table is
    refused naming `biology`; an error inside the table propagates with its key and BC1 row; no key -> biology None."""
    p2lib.need(p2lib.PERU_MESH, what="derived mesh")
    base = {"mesh_path": str(p2lib.PERU_MESH)}
    cfg = ri.resolve_run_config({**base, "biology": B.bio_table()})
    assert _bio(cfg) == bi.resolve_biology_table(B.bio_table())
    assert _bio(ri.resolve_run_config(base)) is None
    for bad in ("on", 5, [1, 2], True):
        with pytest.raises(ValueError, match="biology"):
            ri.resolve_run_config({**base, "biology": bad})
    with pytest.raises(ValueError) as ei:
        ri.resolve_run_config({**base, "biology": B.bio_table(egg_duration_a=-1.0)})
    assert "egg_duration_a" in str(ei.value) and BC1 in str(ei.value)


def test_bc3_a_bad_table_in_the_file_is_refused_by_load_run_config_before_any_run(tmp_path):
    """BC3 through load_run_config: unknown key, wrong-mode key; the message names the key."""
    p2lib.need(p2lib.PERU_MESH, what="derived mesh")
    for over, key in ((dict(lenght_hatch_mm=1.0), "lenght_hatch_mm"), (dict(kz_file="/x/kz.nc"), "kz_file")):
        f = _cfg_file(tmp_path, f"bad_{key}.toml", biology=B.bio_table(**over))
        with pytest.raises(ValueError) as ei:
            ri.load_run_config(environ={ENV: str(f)})
        assert key in str(ei.value)
    good = B.bio_table()
    assert _bio(ri.load_run_config(environ={ENV: str(_cfg_file(tmp_path, "good.toml", biology=good))})) is not None


# ------------------------------------------------------------------------------------------------- BC2: the C6 INFO line
def _c6_lines(lines):
    return [ln.rstrip() for ln in lines if "mesh_path=" in ln and "w_source=" in ln]


def test_bc2_c6_info_line_ends_with_biology_on_only_with_the_table(tmp_path):
    """BC2: a run whose config has [biology] logs the C6 INFO line ending ` biology=on` (after lifetime_s=...); the same
    config without the table logs today's line (no `biology`); the two lines are equal up to the suffix. Also
    kelp_run_config(pset).biology is the resolved settings / None and kelp_biology_settings(pset) agrees (BC3)."""
    p2lib.need(p2lib.PERU_MESH, *p2lib.W10.values(), what="derived mesh / W10 forcing")
    lines, psets = {}, {}
    for tag, bio in (("on", B.bio_table()), ("off", None)):
        f = _cfg_file(tmp_path, f"{tag}.toml", biology=bio if bio is not None else MISSING)
        pset = B.bio_pset(3)
        with p2lib.capture_logs() as got:
            B.run_kelp(pset, f, steps=1)
        lines[tag], psets[tag] = _c6_lines(got), pset
    assert lines["on"] and lines["off"], "no C6 INFO line"
    on, off = lines["on"][-1], lines["off"][-1]
    assert on.endswith(" biology=on"), on
    assert "biology" not in off and not off.endswith("biology=on"), off
    assert on[: -len(" biology=on")] == off, "only the suffix differs"
    assert _bio(ri.kelp_run_config(psets["on"])) == bi.resolve_biology_table(B.bio_table())
    assert _bio(ri.kelp_run_config(psets["off"])) is None
    assert bi.kelp_biology_settings(psets["on"]) == bi.resolve_biology_table(B.bio_table())
    assert bi.kelp_biology_settings(psets["off"]) is None


# ------------------------------------------------------------------------------------------------- BC2 / BS14 (7): stock path
class _Records(logging.Handler):
    def __init__(self):
        super().__init__(level=logging.DEBUG)
        self.messages = []

    def emit(self, record):
        self.messages.append(record.getMessage())


def _stock_run(out, env_value):
    """One stock-path execute (no AdvectionRK4_3D_KELP): 3 particles, 1 step, output at `out`, PARCELS_KELP_CONFIG =
    env_value (None = unset). Returns the log messages of the whole `parcels` logger tree (DEBUG and up) it produced, with
    this run's own output path (and nothing else) replaced by "<output>": every run writes to its own file, and BC2's
    "exactly what it does today" includes the existing INFO line that names it."""
    h = _Records()
    lg = logging.getLogger("parcels")
    old = lg.level
    lg.addHandler(h)
    lg.setLevel(logging.DEBUG)
    try:
        pset = B.bio_pset(3)
        pf = parcels.ParticleFile(str(out), outputdt=B.DT_S, mode="w")
        with p2lib.kelp_env(config=env_value):
            pset.execute(parcels.kernels.AdvectionRK4_3D, dt=B.DT_S, runtime=B.DT_S, output_file=pf, verbose_progress=False)
    finally:
        lg.removeHandler(h)
        lg.setLevel(old)
    return [m.replace(str(out), "<output>") for m in h.messages]


def test_bc2_the_stock_path_refuses_a_readable_config_with_biology_and_changes_nothing_otherwise(tmp_path):
    """BC2 (D-273 M6 Q1) / BS14 (7): at the start of a stock execute, iff PARCELS_KELP_CONFIG is a non-empty value naming a
    regular file that reads as UTF-8 TOML with a TOP-LEVEL key `biology` -> ValueError naming PARCELS_KELP_CONFIG, the path,
    `biology` and "MERGE_SPEC v1.84 BC2", before any output file exists. Every other case -- unset, "", a missing file, a
    directory, a FIFO (never opened), a file that is not UTF-8 TOML, invalid TOML, a valid file without `biology`, a
    nested `other.biology` -- raises nothing, logs nothing of its own, writes an output table equal to the unset run's, and
    leaves the file untouched; the check imports no biology module and no numba.cuda. One test (one execute per case) so that
    the refused case, which fails on today's code, decides the result."""
    p2lib.need(p2lib.PERU_MESH, *p2lib.W10.values(), what="derived mesh / W10 forcing")
    import pyarrow.parquet as pq

    cfgs = tmp_path / "cfgs"
    cfgs.mkdir()
    # --- the refused cases (a top-level key `biology`, table or not) come first
    refused = {
        "table": f'mesh_path = "{p2lib.PERU_MESH}"\n[biology]\nseed = 1\n',
        "only_table": "[biology]\n",
        "scalar": "biology = 3\n",
        "inline": 'biology = { seed = 1 }\nother = "x"\n',
    }
    for name, text in refused.items():
        p = cfgs / f"{name}.toml"
        p.write_text(text)
        out = tmp_path / f"refused_{name}.parquet"
        with pytest.raises(ValueError) as ei:
            _stock_run(out, str(p))
        msg = str(ei.value)
        assert ENV in msg and str(p) in msg and "biology" in msg and BC2 in msg, f"{name}: {msg}"
        assert not out.exists(), f"{name}: a refusal leaves no output file"
    # --- the baseline and the silent cases
    base_msgs = _stock_run(tmp_path / "base.parquet", None)
    base = pq.read_table(str(tmp_path / "base.parquet"))
    silent = {}
    (cfgs / "dir").mkdir()
    silent["directory"] = str(cfgs / "dir")
    silent["missing"] = str(cfgs / "no_such_file.toml")
    silent["empty_string"] = ""
    p = cfgs / "bytes.toml"
    p.write_bytes(b"\xff\xfe\x00 not utf-8 \x80\x81")
    silent["not_utf8"] = str(p)
    p = cfgs / "invalid.toml"
    p.write_text("this is = = not toml [[[\n")
    silent["invalid_toml"] = str(p)
    p = cfgs / "no_bio.toml"
    p.write_text(f'mesh_path = "{p2lib.PERU_MESH}"\nw_surface = "fixw"\nunknown_key = 5\n')       # no key is checked
    silent["no_biology_key"] = str(p)
    p = cfgs / "nested.toml"
    p.write_text("[other]\nbiology = 1\n[other.biology2]\nx = 1\n")
    silent["nested_biology"] = str(p)
    fifo = cfgs / "fifo.toml"
    os.mkfifo(fifo)
    silent["fifo"] = str(fifo)
    before = {k: (os.stat(v).st_mtime_ns, os.stat(v).st_size) for k, v in silent.items() if v and os.path.exists(v)
              and k != "fifo"}
    opened = threading.Event()

    def _writer():                                    # completes only if somebody opens the FIFO for reading
        fd = os.open(str(fifo), os.O_WRONLY)
        opened.set()
        os.close(fd)

    t = threading.Thread(target=_writer, daemon=True)
    t.start()
    mods_before = set(sys.modules)
    for name, value in silent.items():
        out = tmp_path / f"silent_{name}.parquet"
        msgs = _stock_run(out, value)
        assert msgs == base_msgs, f"{name}: the stock path logged something of its own: {set(msgs) ^ set(base_msgs)}"
        assert pq.read_table(str(out)).equals(base, check_metadata=True), f"{name}: output differs from the unset run"
    assert not opened.is_set(), "the stock path opened the FIFO"
    fd = os.open(str(fifo), os.O_RDONLY | os.O_NONBLOCK)              # release the helper thread
    t.join(timeout=10)
    os.close(fd)
    new = {m for m in set(sys.modules) - mods_before if m.startswith(("parcels.gpu.bio", "parcels.gpu.cuda", "numba.cuda"))}
    assert not new, f"the check imported {sorted(new)}"
    for k, v in before.items():
        st = os.stat(silent[k])
        assert (st.st_mtime_ns, st.st_size) == v, f"{k}: the file was written"


def test_bc2_a_kelp_path_run_with_biology_is_not_refused_by_the_stock_check(tmp_path):
    """BC2: the stock-path refusal applies to an execute WITHOUT AdvectionRK4_3D_KELP only; the same config file runs on the
    KELP path (and the biology is on: kelp_biology_settings is not None)."""
    p2lib.need(p2lib.PERU_MESH, *p2lib.W10.values(), what="derived mesh / W10 forcing")
    f = _cfg_file(tmp_path, "kelp.toml", biology=B.bio_table())
    pset = B.bio_pset(3)
    B.run_kelp(pset, f, steps=1)
    assert bi.kelp_biology_settings(pset) is not None
    stock = B.bio_pset(3)
    with pytest.raises(ValueError) as ei:
        with p2lib.kelp_env(config=f):
            stock.execute(parcels.kernels.AdvectionRK4_3D, dt=B.DT_S, runtime=B.DT_S, verbose_progress=False)
    assert "biology" in str(ei.value) and BC2 in str(ei.value)

