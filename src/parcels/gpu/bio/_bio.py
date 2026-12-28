"""KELP-path larval biology, CPU build and host functions: the implementation module of ``parcels.gpu.bio.interfaces``
(MERGE_SPEC v1.8 "Implementation modules and binding", v1.27; Phase 6 rows v1.82-v1.91, v1.98; BUILD tasks 1 and 2,
P6-B12a).

This module must not import ``parcels.gpu.bio.interfaces`` (that module binds to this one), ``numba.cuda`` or
``parcels.gpu.cuda`` (v1.53 CX1). It is the CPU twin of the biology function B: the source of B is
``parcels.gpu.bio._bcore`` (plain Python, one source for the CPU and the device), compiled here with Numba ``@njit``
(``cache=True``, fastmath off, no ``parallel``; MB1) over helpers of plain float64 operators. One IEEE float64
operation per helper call, in the rows' order, no FMA (a Numba CPU build without ``fastmath`` does not contract), no
transcendental function (MB4).

Done here (BUILD tasks 1 and 2, numerics part): the settings (BC1-BC3), the host constants (BC1 conversions, GR2, LT3,
LT4, DV2, DV4), the biology columns (BS3, BS11), the temperature record and sampling (TS1-TS4, TS6, KD1-KD5), growth
and stage (GR1-GR6), the lethal counter (LT1-LT5), the death records (BS4, BS5, BS6 (3), BS9), the early exit (BS2),
the per-step scalars (TS3, SN5) and the accessors. B also holds the diel migration and the vertical random
walk in constant Kz mode, because BS8's order includes them and the G6.2 tests of those rows run with them on.
BUILD task 3 (P6-B3a) adds the sun times and the sun table (SN1, SN2) on the host, NumPy float64 (MB4), and the
astronomical day / night of B (SN3, in ``_bcore``).

Not done here (later task; the names exist and raise NotImplementedError naming the task): the Kz file records, cleaning
and sub-step counts (KZ2-KZ4, RW4, task B4); ``bio_apply`` refuses the Kz file mode before any larva is processed.

The set's biology state on the run path is the duck-typed object ``pset._kelp.bio`` (class ``BiologyRunState`` below,
which the run path of P6-B12b creates); the accessors read it.
"""
from __future__ import annotations

import datetime
import hashlib
import json
import math
import types
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from numba import njit

from parcels.gpu.rng import _cpu as _rng_cpu

from . import _bcore

F64 = np.ndarray
F32 = np.ndarray
I8 = np.ndarray
I32 = np.ndarray
I64 = np.ndarray
U16 = np.ndarray

# stage / status / cause codes (MERGE_SPEC v1.83 BS1, BS3; v1.12 + BS5)
_ALIVE = 1
_OUTSIDE = 3
_FIXED_DT_ROW = "MERGE_SPEC v1.83 BS4"
_BC1 = "MERGE_SPEC v1.84 BC1"
_BC3 = "MERGE_SPEC v1.84 BC3"
_NAN32_BITS = 0x7FC00000
_NAN32 = np.uint32(_NAN32_BITS).view(np.float32)

_KEYS = (
    "seed", "temperature_file", "temperature_variable", "length_init_mm", "length_hatch_mm", "length_feeding_mm",
    "growth_c1_mm_per_day", "growth_c2_mm_per_day_per_degc", "growth_t_thres_degc", "lethal_class_by",
    "lethal_class_bounds", "lethal_cold_degc", "lethal_warm_degc", "lethal_exposure_hours", "beaching",
    "migration_depth_by", "migration_age_bounds_days", "day_depth_m", "night_depth_m", "vmax_m_per_s",
    "daynight_mode", "sun_zenith_deg", "sunrise_utc_h", "sunset_utc_h", "kz_source", "kz_constant_m2_per_s",
    "kz_file", "kz_variable", "kz_substep_c_curv", "kz_substep_c_jump", "kz_substep_max",
)

_SN = "MERGE_SPEC v1.88 SN1, SN2"
_B4 = "BUILD task B4 (Kz file mode, KZ2-KZ6, RW4)"


# ============================================================================================= settings (v1.84)
@dataclass(frozen=True)
class BiologySettings:
    """The resolved ``[biology]`` table (MERGE_SPEC v1.84 BC1-BC3); fields as the contract stub."""

    seed: int
    temperature_file: str
    temperature_variable: str
    length_init_mm: float
    length_hatch_mm: float
    length_feeding_mm: float
    growth_c1_mm_per_day: float
    growth_c2_mm_per_day_per_degc: float
    growth_t_thres_degc: float
    lethal_class_by: str
    lethal_class_bounds: tuple
    lethal_cold_degc: tuple
    lethal_warm_degc: tuple
    lethal_exposure_hours: float
    beaching: bool
    migration_depth_by: str
    migration_age_bounds_days: tuple
    day_depth_m: tuple
    night_depth_m: tuple
    vmax_m_per_s: float
    daynight_mode: str
    sun_zenith_deg: float | None
    sunrise_utc_h: float | None
    sunset_utc_h: float | None
    kz_source: str
    kz_constant_m2_per_s: float | None
    kz_file: str | None
    kz_variable: str | None
    kz_substep_c_curv: float
    kz_substep_c_jump: float
    kz_substep_max: int


def _refuse(key, value, why):
    raise ValueError(f"[biology] {key} = {value!r}: {why} ({_BC1})")


def _is_num(v):
    return isinstance(v, (int, float, np.integer, np.floating)) and not isinstance(v, (bool, np.bool_))


def _scalar(table, key, *, finite=True, lo=None, hi=None, lo_open=False, hi_open=False, form=""):
    """A float key of ``table`` (an int is accepted and widened): finite unless ``finite`` is False; bounds on request."""
    v = table[key]
    if not _is_num(v):
        _refuse(key, v, f"a number is required{form}")
    x = float(v)
    if finite and not math.isfinite(x):
        _refuse(key, v, f"must be finite{form}")
    if math.isnan(x):
        _refuse(key, v, f"must not be NaN{form}")
    if lo is not None and (x <= lo if lo_open else x < lo):
        _refuse(key, v, f"must be {'>' if lo_open else '>='} {lo!r}{form}")
    if hi is not None and (x >= hi if hi_open else x > hi):
        _refuse(key, v, f"must be {'<' if hi_open else '<='} {hi!r}{form}")
    return x


def _floats(table, key):
    """A key that is a number (n = 1) or a list of numbers, as a tuple of floats (NaN refused here, infinities by the caller)."""
    v = table[key]
    items = list(v) if isinstance(v, (list, tuple)) else [v]
    if not items:
        _refuse(key, v, "an empty list")
    out = []
    for x in items:
        if not _is_num(x) or math.isnan(float(x)):
            _refuse(key, v, "every entry must be a number (not NaN)")
        out.append(float(x))
    return tuple(out)


def _need(table, key, why=""):
    if key not in table:
        raise ValueError(f"[biology] {key}: required key missing{why} ({_BC1})")


def _absent(table, key, other):
    if key in table:
        raise ValueError(f"[biology] {key} = {table[key]!r}: only used with {other}, refused in this mode ({_BC3})")


def _strictly_increasing(key, v, vals):
    for a, b in zip(vals[:-1], vals[1:]):
        if not a < b:
            _refuse(key, v, "must be strictly increasing")


def resolve_biology_table(table: Mapping[str, object]) -> BiologySettings:
    """Validate and resolve the ``[biology]`` table of the run config (MERGE_SPEC v1.84 BC1-BC3)."""
    if not isinstance(table, Mapping):
        raise ValueError(f"[biology] must be a table, got {type(table).__name__} ({_BC1})")
    for k in table:
        if k not in _KEYS:
            raise ValueError(f"[biology] unknown key {k!r} ({_BC3}; valid keys: {', '.join(_KEYS)})")
    t = dict(table)
    for k in ("seed", "temperature_file", "temperature_variable", "length_init_mm", "length_hatch_mm", "length_feeding_mm",
              "growth_c1_mm_per_day", "growth_c2_mm_per_day_per_degc", "growth_t_thres_degc", "lethal_cold_degc",
              "lethal_warm_degc", "lethal_exposure_hours", "beaching", "day_depth_m", "night_depth_m", "vmax_m_per_s",
              "kz_substep_c_curv", "kz_substep_c_jump", "kz_substep_max"):
        _need(t, k)
    seed = t["seed"]
    if isinstance(seed, bool) or not isinstance(seed, (int, np.integer)) or not 0 <= int(seed) < 2 ** 64:
        _refuse("seed", seed, "an integer 0 <= seed < 2**64 is required")
    for k in ("temperature_file", "temperature_variable"):
        if not isinstance(t[k], str) or not t[k]:
            _refuse(k, t[k], "a non-empty string is required")
    # growth and stage lengths
    init = _scalar(t, "length_init_mm", lo=0.0)
    hatch = _scalar(t, "length_hatch_mm")
    feeding = _scalar(t, "length_feeding_mm")
    if not init < hatch:
        raise ValueError(f"[biology] length_init_mm = {t['length_init_mm']!r} must be < length_hatch_mm = "
                         f"{t['length_hatch_mm']!r} ({_BC1})")
    if not hatch <= feeding:
        raise ValueError(f"[biology] length_hatch_mm = {t['length_hatch_mm']!r} must be <= length_feeding_mm = "
                         f"{t['length_feeding_mm']!r} ({_BC1})")
    c1 = _scalar(t, "growth_c1_mm_per_day")
    c2 = _scalar(t, "growth_c2_mm_per_day_per_degc", lo=0.0)
    tth = _scalar(t, "growth_t_thres_degc")
    if not c1 + c2 * tth >= 0.0:
        raise ValueError(f"[biology] growth_c1_mm_per_day = {t['growth_c1_mm_per_day']!r} with "
                         f"growth_c2_mm_per_day_per_degc = {t['growth_c2_mm_per_day_per_degc']!r} and growth_t_thres_degc = "
                         f"{t['growth_t_thres_degc']!r}: C1 + C2 * T_thres must be >= 0 (no shrinking) ({_BC1})")
    # lethal temperature
    by = t.get("lethal_class_by", "none")
    if by not in ("none", "age", "length"):
        _refuse("lethal_class_by", by, 'must be "none", "age" or "length"')
    cold = _floats(t, "lethal_cold_degc")
    warm = _floats(t, "lethal_warm_degc")
    for x in cold:
        if x == math.inf:
            _refuse("lethal_cold_degc", t["lethal_cold_degc"], "must be finite or -inf (side off)")
    for x in warm:
        if x == -math.inf:
            _refuse("lethal_warm_degc", t["lethal_warm_degc"], "must be finite or +inf (side off)")
    if by == "none" and len(cold) != 1:
        _refuse("lethal_cold_degc", t["lethal_cold_degc"], 'one pair of limits is required with lethal_class_by "none"')
    if len(warm) != len(cold):
        _refuse("lethal_warm_degc", t["lethal_warm_degc"], f"must have the {len(cold)} entries of lethal_cold_degc "
                                                          f"(one per class)")
    for c_, w_ in zip(cold, warm):
        if not c_ < w_:
            raise ValueError(f"[biology] lethal_cold_degc = {t['lethal_cold_degc']!r} must be < lethal_warm_degc = "
                             f"{t['lethal_warm_degc']!r} for every class ({_BC1})")
    bounds = ()
    if by == "none":
        if len(cold) != 1:
            _refuse("lethal_cold_degc", t["lethal_cold_degc"], 'one pair of limits is required with lethal_class_by "none"')
        _absent(t, "lethal_class_bounds", 'lethal_class_by "age" or "length"')
    else:
        _need(t, "lethal_class_bounds", f' (lethal_class_by "{by}")')
        bounds = _floats(t, "lethal_class_bounds")
        for x in bounds:
            if not math.isfinite(x):
                _refuse("lethal_class_bounds", t["lethal_class_bounds"], "every bound must be finite")
        if len(bounds) != len(cold) - 1:
            _refuse("lethal_class_bounds", t["lethal_class_bounds"],
                    f"must have n - 1 = {len(cold) - 1} entries for the {len(cold)} classes of lethal_cold_degc")
        _strictly_increasing("lethal_class_bounds", t["lethal_class_bounds"], bounds)
    expo = _scalar(t, "lethal_exposure_hours", lo=0.0)
    if not isinstance(t["beaching"], (bool, np.bool_)):
        _refuse("beaching", t["beaching"], "a boolean is required")
    # migration
    mby = t.get("migration_depth_by", "fixed")
    if mby not in ("fixed", "age"):
        _refuse("migration_depth_by", mby, 'must be "fixed" or "age"')
    day = _floats(t, "day_depth_m")
    night = _floats(t, "night_depth_m")
    for k, vals in (("day_depth_m", day), ("night_depth_m", night)):
        for x in vals:
            if not math.isfinite(x) or x < 0.0:
                _refuse(k, t[k], "every depth must be finite and >= 0")
    if len(night) != len(day):
        _refuse("night_depth_m", t["night_depth_m"], f"must have the {len(day)} entries of day_depth_m (one per class)")
    mbounds = ()
    if mby == "fixed":
        if len(day) != 1:
            _refuse("day_depth_m", t["day_depth_m"], 'one depth is required with migration_depth_by "fixed"')
        _absent(t, "migration_age_bounds_days", 'migration_depth_by "age"')
    else:
        _need(t, "migration_age_bounds_days", ' (migration_depth_by "age")')
        mbounds = _floats(t, "migration_age_bounds_days")
        for x in mbounds:
            if not math.isfinite(x) or x < 0.0:
                _refuse("migration_age_bounds_days", t["migration_age_bounds_days"], "every bound must be finite and >= 0")
        if len(mbounds) != len(day) - 1:
            _refuse("migration_age_bounds_days", t["migration_age_bounds_days"],
                    f"must have n - 1 = {len(day) - 1} entries for the {len(day)} depths of day_depth_m")
        _strictly_increasing("migration_age_bounds_days", t["migration_age_bounds_days"], mbounds)
    vmax = _scalar(t, "vmax_m_per_s", lo=0.0)
    # day / night
    dmode = t.get("daynight_mode", "astronomical")
    if dmode not in ("astronomical", "clock"):
        _refuse("daynight_mode", dmode, 'must be "astronomical" or "clock"')
    zen = sr = ss = None
    if dmode == "astronomical":
        _need(t, "sun_zenith_deg", ' (daynight_mode "astronomical")')
        zen = _scalar(t, "sun_zenith_deg", lo=90.0, hi=180.0, hi_open=True)
        _absent(t, "sunrise_utc_h", 'daynight_mode "clock"')
        _absent(t, "sunset_utc_h", 'daynight_mode "clock"')
    else:
        _need(t, "sunrise_utc_h", ' (daynight_mode "clock")')
        _need(t, "sunset_utc_h", ' (daynight_mode "clock")')
        sr = _scalar(t, "sunrise_utc_h", lo=0.0, hi=24.0, hi_open=True)
        ss = _scalar(t, "sunset_utc_h", lo=0.0, hi=24.0, hi_open=True)
        if sr == ss:
            raise ValueError(f"[biology] sunrise_utc_h = {t['sunrise_utc_h']!r} must differ from sunset_utc_h = "
                             f"{t['sunset_utc_h']!r} ({_BC1})")
        _absent(t, "sun_zenith_deg", 'daynight_mode "astronomical"')
    # Kz
    ksrc = t.get("kz_source", "constant")
    if ksrc not in ("constant", "file"):
        _refuse("kz_source", ksrc, 'must be "constant" or "file"')
    kc = kfile = kvar = None
    if ksrc == "constant":
        _need(t, "kz_constant_m2_per_s", ' (kz_source "constant")')
        kc = _scalar(t, "kz_constant_m2_per_s", lo=0.0)
        _absent(t, "kz_file", 'kz_source "file"')
        _absent(t, "kz_variable", 'kz_source "file"')
    else:
        _need(t, "kz_file", ' (kz_source "file")')
        _need(t, "kz_variable", ' (kz_source "file")')
        for k in ("kz_file", "kz_variable"):
            if not isinstance(t[k], str) or not t[k]:
                _refuse(k, t[k], "a non-empty string is required")
        kfile, kvar = t["kz_file"], t["kz_variable"]
        _absent(t, "kz_constant_m2_per_s", 'kz_source "constant"')
    curv = _scalar(t, "kz_substep_c_curv", lo=0.0, lo_open=True)
    jump = _scalar(t, "kz_substep_c_jump", lo=0.0, lo_open=True)
    nmax = t["kz_substep_max"]
    if isinstance(nmax, (bool, np.bool_)) or not isinstance(nmax, (int, np.integer)) or int(nmax) < 1:
        _refuse("kz_substep_max", nmax, "an integer >= 1 is required")
    return BiologySettings(
        seed=int(seed), temperature_file=t["temperature_file"], temperature_variable=t["temperature_variable"],
        length_init_mm=init, length_hatch_mm=hatch, length_feeding_mm=feeding, growth_c1_mm_per_day=c1,
        growth_c2_mm_per_day_per_degc=c2, growth_t_thres_degc=tth, lethal_class_by=by, lethal_class_bounds=bounds,
        lethal_cold_degc=cold, lethal_warm_degc=warm, lethal_exposure_hours=expo, beaching=bool(t["beaching"]),
        migration_depth_by=mby, migration_age_bounds_days=mbounds, day_depth_m=day, night_depth_m=night, vmax_m_per_s=vmax,
        daynight_mode=dmode, sun_zenith_deg=zen, sunrise_utc_h=sr, sunset_utc_h=ss, kz_source=ksrc,
        kz_constant_m2_per_s=kc, kz_file=kfile, kz_variable=kvar, kz_substep_c_curv=curv, kz_substep_c_jump=jump,
        kz_substep_max=int(nmax))


def biology_settings_json(settings: BiologySettings) -> str:
    """The canonical JSON of the resolved table (MERGE_SPEC v1.91 BO4; v1.83 BS12): the BC1 keys present in the table,
    sorted, one line, numbers as ``repr`` of the Python float / int (a one-class list is written as the scalar)."""
    out = {}
    for k in _KEYS:
        v = getattr(settings, k)
        if v is None or (isinstance(v, tuple) and len(v) == 0):
            continue
        if isinstance(v, tuple):
            v = v[0] if len(v) == 1 else list(v)
        out[k] = v
    return json.dumps(out, sort_keys=True, separators=(",", ":"))


def check_fixed_dt(set_dt: float, dt: float) -> None:
    """The fixed-dt rule of a biology set (MERGE_SPEC v1.83 BS4, BS12; D-270 F2)."""
    if set_dt == dt:
        return None
    raise ValueError(f"dt = {dt!r} s differs from the set's dt = {set_dt!r} s: with [biology] the dt is fixed for the "
                     f"set's life, ages are counted in steps ({_FIXED_DT_ROW})")


@dataclass(frozen=True)
class BiologyConstants:
    """Host-computed constants and tables of a biology run; fields as the contract stub."""

    dt_s: float
    abs_dt_s: float
    dt_days: float
    d_steps: int
    dz_max_m: float
    growth_c1: float
    growth_c2: float
    growth_t_thres: float
    length_hatch_mm: float
    length_feeding_mm: float
    beaching: bool
    lethal_class_mode: int
    lethal_bounds: F64
    lethal_cold: F64
    lethal_warm: F64
    migration_mode: int
    migration_bounds_steps: I64
    day_depth_m: F64
    night_depth_m: F64
    daynight_mode: int
    kz_mode: int
    kz_constant: float
    seed: int


def biology_constants(settings: BiologySettings, dt: float) -> BiologyConstants:
    """The BiologyConstants of a run (MERGE_SPEC v1.84 BC1; conversions in Python float, then int; BC1, LT2)."""
    dt = float(dt)
    if not math.isfinite(dt) or dt == 0.0 or dt != math.floor(dt):
        raise ValueError(f"biology_constants: dt = {dt!r} s must be a non-zero integer value (BS4, {_BC1})")
    a = abs(dt)
    d_steps = int(math.ceil(settings.lethal_exposure_hours * 3600 / a))
    if d_steps > 65535:
        raise ValueError(f"[biology] lethal_exposure_hours = {settings.lethal_exposure_hours!r} h gives D_steps = {d_steps} "
                         f"steps at dt = {dt!r} s, above the uint16 counter's 65535 (LT2, {_BC1})")
    if settings.lethal_class_by == "age":
        mode = 1
        lb = np.array([float(int(math.ceil(b * 86400 / a))) for b in settings.lethal_class_bounds], dtype=np.float64)
    elif settings.lethal_class_by == "length":
        mode = 2
        lb = np.array(settings.lethal_class_bounds, dtype=np.float64)
    else:
        mode = 0
        lb = np.zeros(0, dtype=np.float64)
    mig = np.array([int(math.ceil(b * 86400 / a)) for b in settings.migration_age_bounds_days], dtype=np.int64)
    return BiologyConstants(
        dt_s=dt, abs_dt_s=a, dt_days=a / 86400.0, d_steps=d_steps, dz_max_m=settings.vmax_m_per_s * a,
        growth_c1=settings.growth_c1_mm_per_day, growth_c2=settings.growth_c2_mm_per_day_per_degc,
        growth_t_thres=settings.growth_t_thres_degc, length_hatch_mm=settings.length_hatch_mm,
        length_feeding_mm=settings.length_feeding_mm, beaching=bool(settings.beaching), lethal_class_mode=mode,
        lethal_bounds=lb, lethal_cold=np.array(settings.lethal_cold_degc, dtype=np.float64),
        lethal_warm=np.array(settings.lethal_warm_degc, dtype=np.float64),
        migration_mode=1 if settings.migration_depth_by == "age" else 0, migration_bounds_steps=mig,
        day_depth_m=np.array(settings.day_depth_m, dtype=np.float64),
        night_depth_m=np.array(settings.night_depth_m, dtype=np.float64),
        daynight_mode=0 if settings.daynight_mode == "astronomical" else 1,
        kz_mode=0 if settings.kz_source == "constant" else 1,
        kz_constant=0.0 if settings.kz_constant_m2_per_s is None else float(settings.kz_constant_m2_per_s),
        seed=int(settings.seed))


# ============================================================================================= state columns (v1.83)
@dataclass
class BiologySoA:
    """The host biology columns (MERGE_SPEC v1.83 BS3, BS10); fields as the contract stub."""

    bio_stage: I8
    bio_cause: I8
    bio_age_steps: I32
    bio_stage_steps: I32
    bio_length: F64
    bio_out_steps: U16
    bio_temperature: F32 | None = None

    @property
    def capacity(self) -> int:
        return int(self.bio_stage.shape[0])


def allocate_biology_soa(capacity: int, temperature_dtype: object | None) -> BiologySoA:
    """A BiologySoA of ``capacity`` FREE slots (MERGE_SPEC v1.83 BS3)."""
    if isinstance(capacity, bool) or not isinstance(capacity, (int, np.integer)) or int(capacity) < 1:
        raise ValueError(f"allocate_biology_soa: capacity must be an integer >= 1, got {capacity!r}")
    if temperature_dtype is not None and np.dtype(temperature_dtype) != np.dtype(np.float32):
        raise ValueError(f"allocate_biology_soa: temperature_dtype must be np.float32 or None (BO8, D-273 M2), got "
                         f"{temperature_dtype!r}")
    n = int(capacity)
    return BiologySoA(np.zeros(n, np.int8), np.zeros(n, np.int8), np.zeros(n, np.int32), np.zeros(n, np.int32),
                      np.zeros(n, np.float64), np.zeros(n, np.uint16),
                      None if temperature_dtype is None else np.full(n, _NAN32, np.float32))


def release_biology(bsoa: BiologySoA, slots: I64, settings: BiologySettings) -> None:
    """The biology release values (MERGE_SPEC v1.83 BS11) at ``slots``."""
    slots = np.asarray(slots, dtype=np.int64).reshape(-1)
    bad = (slots < 0) | (slots >= bsoa.capacity)
    if bad.any():
        raise ValueError(f"release_biology: slots {slots[bad][:10].tolist()} are outside [0, {bsoa.capacity})")
    bsoa.bio_stage[slots] = 1
    bsoa.bio_cause[slots] = 0
    bsoa.bio_age_steps[slots] = 0
    bsoa.bio_stage_steps[slots] = 0
    bsoa.bio_length[slots] = settings.length_init_mm
    bsoa.bio_out_steps[slots] = 0
    if bsoa.bio_temperature is not None:
        bsoa.bio_temperature[slots] = _NAN32


def bio_death_time(t_release: F64, bio_stage: I8, bio_age_steps: I32, dt: float) -> F64:
    """The derived death time (MERGE_SPEC v1.83 BS4; v1.91 BO1): t_release + bio_age_steps * dt where bio_stage == 0."""
    t_release = np.asarray(t_release, dtype=np.float64)
    stage = np.asarray(bio_stage)
    age = np.asarray(bio_age_steps)
    if not (t_release.shape == stage.shape == age.shape):
        raise ValueError("bio_death_time: arrays of equal length are required")
    with np.errstate(invalid="ignore"):
        dead = t_release + age.astype(np.float64) * float(dt)
    return np.where(stage == 0, dead, np.nan)


# ============================================================================================= temperature (v1.85)
@dataclass(frozen=True)
class RecordTracer:
    """One temperature record on the CPU path (MERGE_SPEC v1.85 TS1; v1.31 TR3)."""

    record: int
    temp: F32


def build_record_tracer(path, variable: str, record: int, mesh) -> RecordTracer:
    """Read one T record (MERGE_SPEC v1.85 TS1) through ``read_tsw(path, variable, record, mesh)`` (R6 rules)."""
    from parcels.kelp.run import interfaces as ri

    temp = ri.read_tsw(path, variable, int(record), mesh)
    if temp.dtype != np.float32:
        raise ValueError(f"build_record_tracer: {variable} of {path} is {temp.dtype.name}; the tracer holds the stored "
                         f"float32 values (MERGE_SPEC v1.85 TS1)")
    return RecordTracer(int(record), temp)


# ============================================================================================= sun times (v1.88)
def _solar(lat_deg, lon_deg, date_utc, zenith_deg):
    """SN1's arithmetic, host NumPy float64: (sunrise, sunset, polar), s after ``date_utc``'s UTC midnight; ``polar``
    marks the finite points without sunrise or sunset. NOAA's General Solar Position equations: Spencer's 1971 series
    for the equation of time (minutes) and the declination (radians) in the fractional year
    gamma = 2 pi / year_days * (day_of_year - 1 + (hour - 12) / 24); the coefficients are the published formula's.
    ``hour`` (UTC) is the event's own (S1 option C, D-309): pass 1 takes 12, then sunrise is recomputed with pass 1's
    sunrise hour and sunset with pass 1's sunset hour, element by element (one extra pass, no iteration). A point is
    ``polar`` if pass 1 or either event's second pass says so. Longitude east positive."""
    lat = np.asarray(lat_deg, dtype=np.float64)
    lon = np.asarray(lon_deg, dtype=np.float64)
    if lat.shape != lon.shape:
        raise ValueError(f"solar_event_times: lat_deg {lat.shape} and lon_deg {lon.shape} must have equal shapes ({_SN})")
    year_days = datetime.date(date_utc.year, 12, 31).timetuple().tm_yday
    day = date_utc.timetuple().tm_yday - 1
    finite = np.isfinite(lat) & np.isfinite(lon)
    with np.errstate(invalid="ignore"):
        phi = np.deg2rad(lat)

        def at_hour(hour):
            """(solar noon in UTC minutes, horizon hour angle in degrees, polar) with the sun taken at ``hour`` UTC."""
            g = 2.0 * np.pi / year_days * (day + (hour - 12.0) / 24.0)
            eqtime = 229.18 * (0.000075 + 0.001868 * np.cos(g) - 0.032077 * np.sin(g)
                               - 0.014615 * np.cos(2 * g) - 0.040849 * np.sin(2 * g))
            decl = (0.006918 - 0.399912 * np.cos(g) + 0.070257 * np.sin(g)
                    - 0.006758 * np.cos(2 * g) + 0.000907 * np.sin(2 * g)
                    - 0.002697 * np.cos(3 * g) + 0.00148 * np.sin(3 * g))
            cos_h0 = np.cos(np.deg2rad(float(zenith_deg))) / (np.cos(phi) * np.cos(decl)) - np.tan(phi) * np.tan(decl)
            noon = 720.0 - 4.0 * lon - eqtime                 # 4 minutes per degree
            return noon, np.rad2deg(np.arccos(cos_h0)), finite & (np.abs(cos_h0) > 1.0)

        noon, h0, polar = at_hour(12.0)
        rise_noon, rise_h0, rise_polar = at_hour((noon - 4.0 * h0) / 60.0)
        set_noon, set_h0, set_polar = at_hour((noon + 4.0 * h0) / 60.0)
        sunrise = np.where(finite, (rise_noon - 4.0 * rise_h0) * 60.0, np.nan)
        sunset = np.where(finite, (set_noon + 4.0 * set_h0) * 60.0, np.nan)
    return sunrise, sunset, polar | rise_polar | set_polar


def solar_event_times(lat_deg: F64, lon_deg: F64, date_utc: datetime.date, zenith_deg: float) -> tuple[F64, F64]:
    """Sunrise and sunset (MERGE_SPEC v1.88 SN1), s after ``date_utc``'s UTC midnight; NaN input gives NaN output;
    ValueError naming the first finite point without sunrise or sunset, and the date."""
    sunrise, sunset, polar = _solar(lat_deg, lon_deg, date_utc, zenith_deg)
    if polar.any():
        q = tuple(int(x) for x in np.argwhere(polar)[0])
        lat, lon = np.asarray(lat_deg, np.float64)[q], np.asarray(lon_deg, np.float64)[q]
        raise ValueError(f"solar_event_times: no sunrise or sunset at point {q} (lat {float(lat)!r}, lon "
                         f"{float(lon)!r}) on {date_utc.isoformat()} at zenith {float(zenith_deg)!r} deg ({_SN})")
    return sunrise, sunset


@dataclass(frozen=True)
class SunTable:
    """The sun table of one UTC date (MERGE_SPEC v1.88 SN2); fields as the contract stub."""

    date_utc: datetime.date
    sunrise: F64
    sunset: F64


def sun_table(mesh, date_utc: datetime.date, zenith_deg: float, t_date_start: float) -> SunTable:
    """The SunTable of ``date_utc`` (MERGE_SPEC v1.88 SN2): (3, ny, nx) sunrise and sunset of the solar days d - 1, d,
    d + 1 at the wet T cells (NaN at dry cells), s since the clock origin; ``t_date_start`` is the time of d's UTC
    midnight. The T-cell coordinates are ``mesh.glamt`` / ``mesh.gphit`` (IF5 (5)). Host only, O(cells)."""
    nlev = np.asarray(mesh.nlev)
    glamt, gphit = getattr(mesh, "glamt", None), getattr(mesh, "gphit", None)
    if glamt is None or gphit is None or np.shape(glamt) != nlev.shape or np.shape(gphit) != nlev.shape:
        raise ValueError(f"sun_table: the mesh object needs the T-cell coordinates glamt and gphit of shape "
                         f"{nlev.shape} (IF5 (5)); got glamt {None if glamt is None else np.shape(glamt)}, gphit "
                         f"{None if gphit is None else np.shape(gphit)} ({_SN})")
    wet = nlev > 0
    lat = np.asarray(gphit, np.float64)[wet]
    lon = np.asarray(glamt, np.float64)[wet]
    sunrise = np.full((3,) + nlev.shape, np.nan, dtype=np.float64)
    sunset = np.full((3,) + nlev.shape, np.nan, dtype=np.float64)
    for k in range(3):
        day = date_utc + datetime.timedelta(days=k - 1)
        sr, ss, polar = _solar(lat, lon, day, zenith_deg)
        if polar.any():
            j, i = (int(x) for x in np.argwhere(wet)[np.argmax(polar)])
            raise ValueError(f"sun_table: no sunrise or sunset at T cell (j, i) = ({j}, {i}) on {day.isoformat()} at "
                             f"zenith {float(zenith_deg)!r} deg ({_SN})")
        shift = float(t_date_start) + (k - 1) * 86400.0
        sunrise[k, wet] = sr + shift
        sunset[k, wet] = ss + shift
    return SunTable(date_utc, sunrise, sunset)


# ============================================================================================= per-step scalars
@dataclass(frozen=True)
class BioStepScalars:
    """The per-step host scalars of B (MERGE_SPEC v1.83 BS6, v1.85 TS3, v1.88 SN5, v1.82 PI9); fields as the stub."""

    t_end: float
    idx_a: int
    idx_b: int
    alpha_end: float
    beta_end: float
    mode_end: int
    step_i: int
    day_flag: int


def bio_step_scalars(bracket, t: float, dt: float, step_i: int, constants: BiologyConstants,
                     settings: BiologySettings, origin_offset_s: float) -> BioStepScalars:
    """The BioStepScalars of one step (MERGE_SPEC v1.85 TS3, v1.88 SN5); Python float expressions (MB4)."""
    if dt != constants.dt_s:
        check_fixed_dt(constants.dt_s, dt)
    t_end = t + dt
    t_end_w = bracket.t_wrapped + dt
    interval = bracket.t_b - bracket.t_a
    alpha = (t_end_w - bracket.t_a) / interval if interval > 0 else 0.0
    if bracket.idx_a == bracket.idx_b or abs(alpha) < 1e-12:
        mode = 0
    elif abs(alpha - 1.0) < 1e-12:
        mode = 1
    else:
        mode = 2
    beta = 1.0 - alpha
    if settings.daynight_mode == "clock":
        hour = ((t_end + origin_offset_s) % 86400.0) / 3600.0
        sr, ss = settings.sunrise_utc_h, settings.sunset_utc_h
        day = (sr <= hour < ss) if sr < ss else not (ss <= hour < sr)
        flag = 1 if day else 0
    else:
        flag = -1
    return BioStepScalars(t_end=t_end, idx_a=int(bracket.idx_a), idx_b=int(bracket.idx_b), alpha_end=alpha, beta_end=beta,
                          mode_end=mode, step_i=int(step_i), day_flag=flag)


# ============================================================================================= Kz (v1.89): task B4
@dataclass(frozen=True)
class KzCleaningCounts:
    """Counts of one Kz record's cleaning (MERGE_SPEC v1.89 KZ3); fields as the contract stub (placeholder of task B4)."""

    n_land: int
    n_negative: int
    n_outside_valid: int


def read_kz_raw(path, variable: str, record: int, mesh) -> tuple[F32, Mapping[str, object]]:
    """One raw Kz record (MERGE_SPEC v1.89 KZ2). NOT YET IMPLEMENTED: placeholder of BUILD task B4."""
    raise NotImplementedError(f"read_kz_raw: {_B4}")


def clean_kz(raw: F32, attrs: Mapping[str, object]) -> tuple[F32, KzCleaningCounts]:
    """The Kz cleaning (MERGE_SPEC v1.89 KZ3). NOT YET IMPLEMENTED: placeholder of BUILD task B4."""
    raise NotImplementedError(f"clean_kz: {_B4}")


def kz_substeps(kz: F32 | float, mesh, abs_dt: float, c_curv: float, c_jump: float, n_max: int) -> tuple[I32, int]:
    """Sub-step counts per column (MERGE_SPEC v1.89 RW4). NOT YET IMPLEMENTED: placeholder of BUILD task B4."""
    raise NotImplementedError(f"kz_substeps: {_B4}")


@dataclass(frozen=True)
class KzRecord:
    """One cleaned Kz record on the CPU path (MERGE_SPEC v1.89 KZ8); fields as the contract stub (placeholder of B4)."""

    record: int
    kz: F32
    kz_nsub: I32
    counts: KzCleaningCounts
    n_capped: int


def build_kz_record(path, variable: str, record: int, mesh, constants: BiologyConstants,
                    settings: BiologySettings) -> KzRecord:
    """read + clean + sub-steps for one Kz record (MERGE_SPEC v1.89). NOT YET IMPLEMENTED: placeholder of task B4."""
    raise NotImplementedError(f"build_kz_record: {_B4}")


# ============================================================================================= B, CPU twin: the build
def _helper(fn):
    return njit(cache=True, error_model="numpy")(fn)


@_helper
def _c_add(a, b):
    return a + b


@_helper
def _c_sub(a, b):
    return a - b


@_helper
def _c_mul(a, b):
    return a * b


@_helper
def _c_div(a, b):
    return a / b


@_helper
def _c_sqrt(a):
    return math.sqrt(a)


@_helper
def _c_fabs(a):
    return abs(a)


@_helper
def _c_fmod(a, b):
    return np.fmod(a, b)         # C fmod: exact, so equal to the device's libdevice fmod


@_helper
def _c_np_max(x, y):
    # np.maximum's result (FK7): x if x > y or x is NaN, else y
    if x > y or x != x:
        return x
    return y


@_helper
def _c_u64(x):
    return np.uint64(x)


@_helper
def _c_f32(x):
    return np.float32(x)


_SHIFT_32 = _rng_cpu._SHIFT_32
_MASK_32 = _rng_cpu._MASK_32
_INV_2_32 = _rng_cpu._INV_2_32
_HALF_INV_2_32 = _rng_cpu._HALF_INV_2_32


@njit(cache=True)
def _c_u1(h):
    """G3's u1 of a hash (v1.15 G3), exact: float64(high 32 bits) * 2^-32 + 2^-33."""
    hi = float((h >> _SHIFT_32) & _MASK_32)
    return hi * _INV_2_32 + _HALF_INV_2_32


def _loop_apply_src(n, slots, pid, step_i, z_in, status_in, reason_in, elem,
                    elem_ji, nlev_e, nx, zw, e3b_f, temp_a, temp_b, mode_end, alpha_end, beta_end,
                    bio_stage, bio_cause, bio_age, bio_ssteps, bio_length, bio_out, bio_temp,
                    lethal_bounds, lethal_cold, lethal_warm, mig_bounds, day_depth, night_depth, kz_nsub,
                    sunrise, sunset,
                    dt_days, d_steps, dz_max, c1, c2, tthres, hatch, feeding, beaching, lethal_mode, mig_mode,
                    day_flag, t_end, kz_mode, kz_const, abs_dt, seed, nlb, nmb, z_out, status_out, reason_out):
    nfail = 0
    for i in range(n):
        zo, so, ro, f = _bio_b(slots[i], pid[i], step_i, z_in[i], status_in[i], reason_in[i], elem[i],  # noqa: F821
                               elem_ji, nlev_e, nx, zw, e3b_f, temp_a, temp_b, mode_end, alpha_end, beta_end,
                               bio_stage, bio_cause, bio_age, bio_ssteps, bio_length, bio_out, bio_temp,
                               lethal_bounds, lethal_cold, lethal_warm, mig_bounds, day_depth, night_depth, kz_nsub,
                               sunrise, sunset,
                               dt_days, d_steps, dz_max, c1, c2, tthres, hatch, feeding, beaching, lethal_mode,
                               mig_mode, day_flag, t_end, kz_mode, kz_const, abs_dt, seed, nlb, nmb)
        z_out[i] = zo
        status_out[i] = so
        reason_out[i] = ro
        nfail += f
    return nfail


def _loop_sample_src(n, elem, z, elem_ji, nlev_e, nx, zw, temp_a, temp_b, mode_end, alpha_end, beta_end, out):
    for i in range(n):
        T, w = _sample_t(elem[i], z[i], elem_ji, nlev_e, nx, zw, temp_a, temp_b, mode_end, alpha_end, beta_end)  # noqa: F821
        out[i] = T


_CPU: dict = {}


def _cpu_build() -> dict:
    """The CPU build of B: ``_bcore``'s code objects, ``@njit(cache=True)`` over the helpers above (one source with the
    device build). Compiled lazily at the first call; the cache tag changes with the sources."""
    if _CPU:
        return _CPU
    tag = hashlib.sha1(Path(_bcore.__file__).read_bytes() + Path(__file__).read_bytes()).hexdigest()[:10]
    g = dict(vars(_bcore))
    g.update(add=_c_add, sub=_c_sub, mul=_c_mul, div=_c_div, sqrt=_c_sqrt, fabs=_c_fabs, fmod=_c_fmod, np_max=_c_np_max,
             u64=_c_u64, f32=_c_f32, sm64=_rng_cpu._splitmix64, rng_hash5=_rng_cpu._hash_one, rng_u1=_c_u1)
    for name, src in (("_fold", _bcore._fold), ("_sample_t", _bcore._sample_t), ("_is_day", _bcore._is_day),
                      ("_bio_b", _bcore._bio_b), ("_loop_apply", _loop_apply_src), ("_loop_sample", _loop_sample_src)):
        fn = types.FunctionType(src.__code__, g, name, src.__defaults__, src.__closure__)
        fn.__qualname__ = f"{name}__cpu_{tag}"
        g[name] = njit(cache=True)(fn)
    _CPU.update(apply=g["_loop_apply"], sample=g["_loop_sample"])
    return _CPU


# ============================================================================================= twin entry points
def _check_arrays(n_expected, **arrs):
    for name, (a, dt) in arrs.items():
        if not isinstance(a, np.ndarray) or a.ndim != 1 or a.shape[0] != n_expected or a.dtype != dt:
            raise ValueError(f"{name}: a 1-D {np.dtype(dt).name} array of length {n_expected} is required, got "
                             f"{getattr(a, 'dtype', type(a).__name__)} {getattr(a, 'shape', '')}")


def _statics(mesh):
    st = mesh.search
    return (np.ascontiguousarray(st.elem_ji, dtype=np.int64), np.ascontiguousarray(st.nlev_e, dtype=np.int32), int(st.nx),
            np.ascontiguousarray(st.zw, dtype=np.float64), np.ascontiguousarray(st.e3b_f, dtype=np.float64))


def _check_tracers(tracer_a, tracer_b, scalars):
    if int(tracer_a.record) != int(scalars.idx_a) or int(tracer_b.record) != int(scalars.idx_b):
        raise ValueError(f"the tracers hold records ({tracer_a.record}, {tracer_b.record}), the step's bracket is "
                         f"({scalars.idx_a}, {scalars.idx_b}) (MERGE_SPEC v1.85 TS1, TS3)")
    for tr in (tracer_a, tracer_b):
        if tr.temp.ndim != 3 or tr.temp.dtype != np.float32:
            raise ValueError("a RecordTracer holds a float32 (K, ny, nx) array (MERGE_SPEC v1.85 TS1)")


def _end_elements(mesh, lon, lat, elem_end, n):
    """The end elements (TS6): ``elem_end`` as given (-1: none), else the CPU ``find_elements``."""
    n_elem = int(mesh.search.nlev_e.shape[0])
    if elem_end is None:
        from parcels.gpu.step import _cpu as step_cpu
        return step_cpu.find_elements(mesh, lon, lat)
    e = np.asarray(elem_end)
    if e.ndim != 1 or e.shape[0] != n or e.dtype.kind not in "iu":
        raise ValueError(f"elem_end: a 1-D integer array of length {n} is required")
    e = e.astype(np.int64)
    if ((e < -1) | (e >= n_elem)).any():
        raise ValueError(f"elem_end: element indices must lie in [-1, {n_elem})")
    return e


def sample_temperature(mesh, tracer_a: RecordTracer, tracer_b: RecordTracer, scalars: BioStepScalars,
                       lon: F64, lat: F64, z: F64, elem_end: I64 | None = None) -> F64:
    """CPU twin of the temperature sampling (MERGE_SPEC v1.85 TS2-TS4, TS6; water cells only; D-273 M4)."""
    _check_tracers(tracer_a, tracer_b, scalars)
    n = int(np.shape(lon)[0])
    _check_arrays(n, lon=(np.asarray(lon), np.float64), lat=(np.asarray(lat), np.float64), z=(np.asarray(z), np.float64))
    lon, lat, z = (np.ascontiguousarray(a, dtype=np.float64) for a in (lon, lat, z))
    e = _end_elements(mesh, lon, lat, elem_end, n)
    elem_ji, nlev_e, nx, zw, _e3b = _statics(mesh)
    out = np.empty(n, dtype=np.float64)
    _cpu_build()["sample"](n, e, z, elem_ji, nlev_e, nx, zw, np.ascontiguousarray(tracer_a.temp),
                           np.ascontiguousarray(tracer_b.temp), int(scalars.mode_end), float(scalars.alpha_end),
                           float(scalars.beta_end), out)
    return out


def _guard_supported(constants, kz_a, kz_b, sun):
    """The behaviours of later tasks, and a missing sun table, are refused before a larva is processed (no silent
    skip)."""
    if constants.kz_mode == 1 or kz_a is not None or kz_b is not None:
        raise NotImplementedError(f"bio_apply: the Kz file mode is not built yet: {_B4}")
    if constants.daynight_mode == 0 and constants.dz_max_m > 0.0 and sun is None:
        raise ValueError("bio_apply: the astronomical day / night with v_max > 0 needs a SunTable (sun_table, "
                         "MERGE_SPEC v1.88 SN2, SN3)")


def _sun_flat(sun, ny, nx):
    """(sunrise, sunset) of ``sun`` flattened for B (empty without a table: read only if v_max > 0)."""
    if sun is None:
        return np.empty(0, dtype=np.float64), np.empty(0, dtype=np.float64)
    for name in ("sunrise", "sunset"):
        a = getattr(sun, name)
        if not isinstance(a, np.ndarray) or a.dtype != np.float64 or a.shape != (3, ny, nx):
            raise ValueError(f"SunTable.{name} must be float64 (3, {ny}, {nx}), got "
                             f"{getattr(a, 'dtype', type(a).__name__)} {getattr(a, 'shape', '')} ({_SN})")
    return np.ascontiguousarray(sun.sunrise).reshape(-1), np.ascontiguousarray(sun.sunset).reshape(-1)


def bio_apply_counted(mesh, bsoa: BiologySoA, slots: I64, particle_id: I64, lon: F64, lat: F64, z: F64,
                      kelp_status: I8, failure_reason: I8, tracer_a: RecordTracer, tracer_b: RecordTracer,
                      kz_a, kz_b, kz_nsub_const: I32 | None, sun, constants: BiologyConstants,
                      scalars: BioStepScalars, elem_end: I64 | None = None):
    """``bio_apply`` and the number of larva-steps in TS4's failure state (the run path adds it to
    ``BiologyCounts.n_nan_t_steps``): returns (z, kelp_status, failure_reason, n_failure_state)."""
    _guard_supported(constants, kz_a, kz_b, sun)
    _check_tracers(tracer_a, tracer_b, scalars)
    slots = np.asarray(slots)
    n = int(slots.shape[0])
    _check_arrays(n, slots=(slots, np.int64), particle_id=(np.asarray(particle_id), np.int64),
                  lon=(np.asarray(lon), np.float64), lat=(np.asarray(lat), np.float64), z=(np.asarray(z), np.float64),
                  kelp_status=(np.asarray(kelp_status), np.int8), failure_reason=(np.asarray(failure_reason), np.int8))
    cap = bsoa.capacity
    if n and ((slots < 0) | (slots >= cap)).any():
        raise ValueError(f"bio_apply: slots outside [0, {cap})")
    lon, lat, z = (np.ascontiguousarray(a, dtype=np.float64) for a in (lon, lat, z))
    e = _end_elements(mesh, lon, lat, elem_end, n)
    elem_ji, nlev_e, nx, zw, e3b = _statics(mesh)
    if constants.kz_mode == 0 and constants.kz_constant > 0.0:
        if kz_nsub_const is None:
            raise ValueError("bio_apply: constant Kz > 0 needs kz_nsub_const, the sub-step counts of RW4 (int32 (ny, nx))")
        nsub = np.ascontiguousarray(kz_nsub_const, dtype=np.int32)
        if nsub.ndim != 2 or nsub.shape != tuple(np.shape(tracer_a.temp)[1:]):
            raise ValueError("bio_apply: kz_nsub_const must be int32 (ny, nx) of the mesh")
    else:
        nsub = np.zeros((1, 1), dtype=np.int32)
    temp_col = bsoa.bio_temperature if bsoa.bio_temperature is not None else np.empty(cap, dtype=np.float32)
    sunrise, sunset = _sun_flat(sun, *np.shape(tracer_a.temp)[1:])
    z_out = np.empty(n, dtype=np.float64)
    s_out = np.empty(n, dtype=np.int8)
    r_out = np.empty(n, dtype=np.int8)
    c = constants
    nfail = _cpu_build()["apply"](
        n, slots, np.ascontiguousarray(particle_id), int(scalars.step_i), z, np.ascontiguousarray(kelp_status),
        np.ascontiguousarray(failure_reason), e, elem_ji, nlev_e, nx, zw, e3b, np.ascontiguousarray(tracer_a.temp),
        np.ascontiguousarray(tracer_b.temp), int(scalars.mode_end), float(scalars.alpha_end), float(scalars.beta_end),
        bsoa.bio_stage, bsoa.bio_cause, bsoa.bio_age_steps, bsoa.bio_stage_steps, bsoa.bio_length, bsoa.bio_out_steps,
        temp_col, np.ascontiguousarray(c.lethal_bounds, dtype=np.float64), np.ascontiguousarray(c.lethal_cold, np.float64),
        np.ascontiguousarray(c.lethal_warm, np.float64), np.ascontiguousarray(c.migration_bounds_steps, np.int64),
        np.ascontiguousarray(c.day_depth_m, np.float64), np.ascontiguousarray(c.night_depth_m, np.float64), nsub,
        sunrise, sunset,
        float(c.dt_days), int(c.d_steps), float(c.dz_max_m), float(c.growth_c1), float(c.growth_c2),
        float(c.growth_t_thres), float(c.length_hatch_mm), float(c.length_feeding_mm), int(bool(c.beaching)),
        int(c.lethal_class_mode), int(c.migration_mode), int(scalars.day_flag), float(scalars.t_end), int(c.kz_mode),
        float(c.kz_constant),
        float(c.abs_dt_s), np.uint64(c.seed), int(c.lethal_bounds.shape[0]), int(c.migration_bounds_steps.shape[0]),
        z_out, s_out, r_out)
    return z_out, s_out, r_out, int(nfail)


def bio_apply(mesh, bsoa: BiologySoA, slots: I64, particle_id: I64, lon: F64, lat: F64, z: F64,
              kelp_status: I8, failure_reason: I8, tracer_a: RecordTracer, tracer_b: RecordTracer,
              kz_a: KzRecord | None, kz_b: KzRecord | None, kz_nsub_const: I32 | None, sun: SunTable | None,
              constants: BiologyConstants, scalars: BioStepScalars,
              elem_end: I64 | None = None) -> tuple[F64, I8, I8]:
    """CPU twin of the biology function B (MERGE_SPEC v1.83 BS2, BS7, BS8, BS9; v1.85-v1.89)."""
    z_new, s_new, r_new, _ = bio_apply_counted(mesh, bsoa, slots, particle_id, lon, lat, z, kelp_status, failure_reason,
                                               tracer_a, tracer_b, kz_a, kz_b, kz_nsub_const, sun, constants, scalars,
                                               elem_end)
    return z_new, s_new, r_new


def bio_record_exit(bsoa: BiologySoA, slots: I64, status_before: I8, status_after: I8) -> None:
    """CPU twin of the death-record block (MERGE_SPEC v1.83 BS6 (3), BS7): ALIVE before, OUTSIDE after, stage 1..3:
    bio_stage = 0, bio_cause = 3; nothing else changes."""
    slots = np.asarray(slots, dtype=np.int64)
    before, after = np.asarray(status_before), np.asarray(status_after)
    if not (slots.shape == before.shape == after.shape) or slots.ndim != 1:
        raise ValueError("bio_record_exit: slots, status_before and status_after must be 1-D arrays of equal length")
    if slots.size and ((slots < 0) | (slots >= bsoa.capacity)).any():
        raise ValueError(f"bio_record_exit: slots outside [0, {bsoa.capacity})")
    st = bsoa.bio_stage[slots]
    kill = (before == _ALIVE) & (after == _OUTSIDE) & (st >= 1) & (st <= 3)
    hit = slots[kill]
    bsoa.bio_stage[hit] = 0
    bsoa.bio_cause[hit] = 3


# ============================================================================================= accessors
@dataclass(frozen=True)
class BiologyCounts:
    """Run counters of a biology set (MERGE_SPEC v1.85 TS4, v1.89 RW4, KZ3); fields as the contract stub."""

    n_nan_t_steps: int
    n_kz_capped_columns: int
    n_kz_land: int
    n_kz_negative: int
    n_kz_outside_valid: int


class BiologyRunState:
    """The biology state of one set on the KELP path, kept by the run path as ``pset._kelp.bio`` (P6-B12b creates it;
    the accessors below read it). Not a contract name.

    settings : BiologySettings          the resolved table.
    constants : BiologyConstants        the host constants for the set's fixed dt.
    bsoa : BiologySoA                   the host biology columns, slot-indexed like ``run.soa``.
    n_nan_t_steps, n_kz_capped_columns, n_kz_land, n_kz_negative, n_kz_outside_valid : int   the run counters.
    refresh : optional callable         called by the accessors before they read ``bsoa`` (the GPU build downloads the
                                        device columns there, HD2 (vi)).
    """

    def __init__(self, settings, constants, bsoa):
        self.settings = settings
        self.constants = constants
        self.bsoa = bsoa
        self.n_nan_t_steps = 0
        self.n_kz_capped_columns = 0
        self.n_kz_land = 0
        self.n_kz_negative = 0
        self.n_kz_outside_valid = 0
        self.refresh = None


def _bio_of(pset, name):
    run = getattr(pset, "_kelp", None)
    if run is None:
        raise ValueError(f"{name}: the set has not run on the KELP path")
    return run, getattr(run, "bio", None)


def kelp_biology_settings(pset) -> BiologySettings | None:
    """The set's resolved ``[biology]`` settings (MERGE_SPEC v1.84 BC3), None for a set without biology (BS14)."""
    _, bio = _bio_of(pset, "kelp_biology_settings")
    return None if bio is None else bio.settings


def kelp_biology_state(pset) -> BiologySoA | None:
    """A copy of the set's host biology columns at the current step boundary (MERGE_SPEC v1.83 BS3)."""
    _, bio = _bio_of(pset, "kelp_biology_state")
    if bio is None:
        return None
    if bio.refresh is not None:
        bio.refresh()
    b = bio.bsoa
    return BiologySoA(*(np.array(getattr(b, f)) for f in ("bio_stage", "bio_cause", "bio_age_steps", "bio_stage_steps",
                                                          "bio_length", "bio_out_steps")),
                      None if b.bio_temperature is None else np.array(b.bio_temperature))


def kelp_output_biology(pset, particle_ids: I64) -> Mapping[str, np.ndarray]:
    """The biology output values a write at the current step boundary gives each particle (MERGE_SPEC v1.91 BO1, BO3,
    BO8): {column: (m,) array} in BO1 order, in the order of ``particle_ids``."""
    run, bio = _bio_of(pset, "kelp_output_biology")
    if bio is None:
        raise ValueError("kelp_output_biology: the set has no biology (MERGE_SPEC v1.83 BS14)")
    if bio.refresh is not None:
        bio.refresh()
    ids = np.asarray(particle_ids, dtype=np.int64).reshape(-1)
    soa, b, c, st = run.soa, bio.bsoa, bio.constants, bio.settings
    slots = run.lookup(ids)
    has = slots >= 0
    live = np.zeros(ids.shape, dtype=bool)
    live[has] = (soa.slot_state[slots[has]] == 1) | (soa.slot_state[slots[has]] == 2)     # PENDING, ACTIVE
    queued = run.is_queued(ids) & ~has
    unknown = ~(live | queued)
    if unknown.any():
        raise ValueError(f"kelp_output_biology: ids {ids[unknown][:10].tolist()} are not particles of the set")
    m = ids.shape[0]
    stage = np.ones(m, np.int8)
    cause = np.zeros(m, np.int8)
    age_s = np.zeros(m, np.float64)
    length = np.full(m, st.length_init_mm, np.float64)
    death = np.full(m, np.nan, np.float64)
    temp = np.full(m, _NAN32, np.float32)
    sl = slots[live]
    stage[live] = b.bio_stage[sl]
    cause[live] = b.bio_cause[sl]
    age_s[live] = b.bio_age_steps[sl].astype(np.float64) * c.abs_dt_s
    length[live] = b.bio_length[sl]
    death[live] = bio_death_time(soa.t_release[sl], b.bio_stage[sl], b.bio_age_steps[sl], c.dt_s)
    if b.bio_temperature is not None:
        temp[live] = b.bio_temperature[sl]
    return {"bio_stage": stage, "bio_cause": cause, "bio_age_s": age_s, "bio_length_mm": length, "bio_death_t": death,
            "bio_temperature": temp}


def kelp_biology_counts(pset) -> BiologyCounts:
    """The set's BiologyCounts. ValueError for a set without biology or one that has not run on the KELP path."""
    _, bio = _bio_of(pset, "kelp_biology_counts")
    if bio is None:
        raise ValueError("kelp_biology_counts: the set has no biology (MERGE_SPEC v1.83 BS14)")
    return BiologyCounts(int(bio.n_nan_t_steps), int(bio.n_kz_capped_columns), int(bio.n_kz_land), int(bio.n_kz_negative),
                         int(bio.n_kz_outside_valid))
