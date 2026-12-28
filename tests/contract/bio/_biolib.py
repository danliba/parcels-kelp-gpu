"""Helpers of the `bio` suite, G6.2 / G6.3 / G6.4 (MERGE_SPEC v1.83 BS, v1.86 GR, v1.87 LT, v1.88 SN / DV, v1.89 RW / KZ).
Owner: test-engineer (P6-T2a2, DRAFT). Nothing here regenerates golden data; fixtures are read only.

RULES (tests/contract/conftest.py classify_failure, MERGE_SPEC v1.37 E5): no assert / pytest.fail / pytest.skip in this
module (an AssertionError raised outside a test file is classified "other"); helpers return data, the test files assert.
The interfaces are imported with plain imports (v1.27 binding rules); nothing imports an implementation module.

Every biology number used by a test is a TEST INPUT chosen here or in the test and recorded there (the contract holds
equation forms only, v1.82). Tolerances come from tolerances.yaml group P6 through `tolerance()` below, read only.

Independent references (computed here by NumPy / Python float code, never by the fork): the SplitMix64 chain and the
uniforms of RW5, the Visser walk with the KZ4 / KZ5 / KZ6 interpolation (vectorised over larvae), the fold of RW6, the
sub-step counts of RW4, the Kz cleaning of KZ3 (the test reads the raw NetCDF values with netCDF4, masking off).

CONTRACT GAP G-1 (fold of an in-range z, RW6 vs RW3 / DV): RW6 writes fold(z) = H - abs(m - H), m = fmod(abs(z), 2H);
for 0 <= z <= H that is H - (H - z) in float64, which differs from z by an ulp unless H - z is exact (z a multiple of
the ulp of H, e.g. a dyadic grid). RW3 ("Kc = 0: z bitwise unchanged"), DV4 / DV6 ("z' == z_t bitwise") and the Kc = 0
test ideas assume the fold is the identity on [0, H]. Tests therefore (a) use dyadic z / depth grids (every operation
exact, both readings agree) wherever a result is compared bitwise after a mixing step with no draw, and (b) accept either
reading, "literal" (the formula) or "shortcut" (identity on [0, H]), UNIFORMLY for a whole comparison (`FOLD_VARIANTS`),
where draws make z non-dyadic. One test (test_g64_random_walk.py::test_rw3_kc_zero_identity_arbitrary_z) states the
contract's identity for arbitrary z and will fail on a literal-fold implementation: that is the gap, for the conductor.
"""
from __future__ import annotations

import bisect
import datetime
import functools
import math
import struct
from pathlib import Path

import numpy as np
import yaml

import p2lib
import parcels.gpu.bio.interfaces as bi
from p0lib import REPO

# ---------------------------------------------------------------------------------------------- fixture roots (ONE line)
#: Root of the Phase 6 fixtures F-SUN (sun/), F-KZ (kz/). Golden (switched at CP2, D-286).
P6_FIXTURE_ROOT = Path.home() / "data" / "golden" / "p6"

SUN_DIR = P6_FIXTURE_ROOT / "sun"
KZ_DIR = P6_FIXTURE_ROOT / "kz"
KZ_VARIABLE = "votkeavt"                          # variable name in the F-KZ files (a run setting, kz_variable)

# KELP status codes (MERGE_SPEC v1.12, BS5; kelp_status int8)
ALIVE, BEACHED, OUTSIDE, NOT_RELEASED, DEAD = 1, 2, 3, 4, 5
NONE_REASON = 0

TOL_YAML = REPO / "orchestra" / "contracts" / "tolerances.yaml"
INF = math.inf
M64 = (1 << 64) - 1


# ---------------------------------------------------------------------------------------------- tolerances (read only)
@functools.cache
def _tolerances() -> dict:
    with open(TOL_YAML) as f:
        return yaml.safe_load(f)["P6"]


def tolerance(name: str) -> dict:
    """The tolerances.yaml P6 entry `name` (searched in G6.1-G6.10) as a dict (abs, rel, ...), plus key "gate"."""
    for gate, entries in _tolerances().items():
        if name in entries:
            out = dict(entries[name])
            out["gate"] = gate
            return out
    raise KeyError(f"no tolerances.yaml P6 entry {name!r}")


def entry_is_exact(name: str) -> bool:
    e = tolerance(name)
    return float(e["abs"]) == 0.0 and float(e["rel"]) == 0.0


# ---------------------------------------------------------------------------------------------- mesh and columns
def mesh():
    return p2lib.get_mesh()


def smesh():
    return p2lib.step_mesh()


@functools.cache
def _columns() -> dict:
    """Named wet columns (j, i), each with all 8 neighbours wet (a column away from the coast):
    deep = largest nlev; shelf = nlev closest to 25; partial = the smallest e3b / dz of the last wet layer among columns
    with 12 <= nlev <= 35 (a clearly partial bottom cell at shelf depth); thin = true floor H closest to 25 m (for the DV3 floor rule)."""
    m = mesh()
    nlev = m.nlev
    wet = nlev > 0
    ok = wet.copy()
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1):
            ok &= np.roll(np.roll(wet, dj, axis=0), di, axis=1)
    ok[0, :] = ok[-1, :] = False
    ok[:, 0] = ok[:, -1] = False
    jj, ii = np.nonzero(ok)
    nl = nlev[jj, ii]
    dz = np.diff(m.zw)
    hh = column_depth(jj, ii)
    last_dz = dz[nl - 1]
    ratio = m.e3b[jj, ii] / last_dz
    deep = int(np.argmax(nl))
    shelf = int(np.argmin(np.abs(nl - 25) + 1000 * (ratio < 0.999)))      # shelf column, a partial bottom or not
    cand = np.nonzero((nl >= 12) & (nl <= 35))[0]                          # a shelf-depth column, so mixing is resolved
    partial = int(cand[np.argmin(ratio[cand])])
    thin = int(np.argmin(np.abs(hh - 25.0)))
    return {k: (int(jj[v]), int(ii[v])) for k, v in
            {"deep": deep, "shelf": shelf, "partial": partial, "thin": thin}.items()}


def columns() -> dict:
    return dict(_columns())


def column_depth(j, i):
    """True floor H_e = zw[nlev-1] + e3b of column(s) (j, i) (MERGE_SPEC v1.5 W6); 0.0 for a dry column."""
    m = mesh()
    j, i = np.asarray(j), np.asarray(i)
    nl = m.nlev[j, i]
    return np.where(nl > 0, m.zw[np.maximum(nl - 1, 0)] + m.e3b[j, i], 0.0)


def elem_index(j: int, i: int) -> int:
    ej = smesh().elem_ji
    return int(np.nonzero((ej[:, 0] == j) & (ej[:, 1] == i))[0][0])


def elem_centre(e: int) -> tuple[float, float]:
    sm = smesh()
    return float(np.mean(sm.corner_lon[e])), float(np.mean(sm.corner_lat[e]))


@functools.cache
def ring_element() -> int:
    """A dry-ring element (index >= n_wet, KELP S7) whose centre is found in itself by find_elements."""
    sm = smesh()
    for e in range(int(sm.n_wet), len(sm.elem_ji)):
        lon, lat = elem_centre(e)
        if int(sm_find(np.array([lon]), np.array([lat]))[0]) == e:
            return e
    raise RuntimeError("no usable ring element")


def sm_find(lon, lat):
    import parcels.gpu.step.interfaces as si
    return si.find_elements(smesh(), np.asarray(lon, np.float64), np.asarray(lat, np.float64))


def mid_level_z(j: int, i: int, k) -> np.ndarray:
    """Depth of the middle of level k of column (j, i), k < nlev - 1 (full layers only)."""
    zw = mesh().zw
    k = np.asarray(k)
    return 0.5 * (zw[k] + zw[k + 1])


# ---------------------------------------------------------------------------------------------- settings and constants
#: Test inputs (recorded; none is a contract number): lengths mm; C1 mm/d, C2 mm/d/degC, T_thres degC; clock hours UTC.
BASE_SETTINGS = dict(
    seed=20131001, temperature_file="unused_by_cpu_twin_tests.nc", temperature_variable="votemper",
    length_hatch_mm=2.5, length_feeding_mm=4.5,
    egg_duration_a=4.1544, egg_duration_b_per_degc=0.038, egg_duration_c=0.0715, egg_duration_d=1.6558,
    egg_duration_i=11.0,                                          # D-308's values (changed 2026-12-28, P6-T2t)
    growth_c1_mm_per_day=0.1, growth_c2_mm_per_day_per_degc=0.02, growth_t_thres_degc=10.0,
    lethal_class_by="none", lethal_class_bounds=(), lethal_cold_degc=(-INF,), lethal_warm_degc=(INF,),
    lethal_exposure_hours=0.0, beaching=False, migration_depth_by="fixed", migration_age_bounds_days=(),
    day_depth_m=(10.0,), night_depth_m=(30.0,), vmax_m_per_s=0.0, daynight_mode="clock", sun_zenith_deg=None,
    sunrise_utc_h=6.0, sunset_utc_h=18.0, kz_source="constant", kz_constant_m2_per_s=0.0, kz_file=None,
    kz_variable=None, kz_substep_c_curv=1.0, kz_substep_c_jump=0.5, kz_substep_max=64,
)


def settings(**over) -> bi.BiologySettings:
    d = dict(BASE_SETTINGS)
    d.update(over)
    return bi.BiologySettings(**d)


def tup(*a):
    return tuple(float(x) for x in a)


# ---------------------------------------------------------------------------------------------- state and forcing
def make_bsoa(n: int, stage=1, length=1.0, age=0, stage_steps=0, out_steps=0, cause=0, temperature=True):
    """A BiologySoA built by hand (not through allocate_biology_soa), scalars broadcast over n slots."""
    def col(v, dt):
        return np.broadcast_to(np.asarray(v, dt), (n,)).copy()
    stage_col, length_col = col(stage, np.int8), col(length, np.float64)
    length_col[(stage_col == 1) & (length_col > 0.0)] = 0.0       # an egg has no length: its column holds -F (GR9)
    return bi.BiologySoA(bio_stage=stage_col, bio_cause=col(cause, np.int8), bio_age_steps=col(age, np.int32),
                         bio_stage_steps=col(stage_steps, np.int32), bio_length=length_col,
                         bio_out_steps=col(out_steps, np.uint16),
                         bio_temperature=np.full(n, np.nan, np.float32) if temperature else None)   # T1': float32 (D-273 M2)


def empty_temp_field() -> np.ndarray:
    m = mesh()
    return np.full(m.e3t.shape, np.nan, np.float32)


def set_column_temp(field: np.ndarray, j: int, i: int, tlev) -> None:
    """Fill WHOLE levels with the values tlev (K,) down to the deepest wet level of column (j, i): every water cell of
    level k holds tlev[k] (TS2 reads eight cells; changed 2026-12-28, P6-T2t, reason D-308; was the one column)."""
    nl = int(mesh().nlev[j, i])
    set_levels(field, np.arange(nl), np.asarray(tlev, np.float64)[:nl])


def set_levels(field: np.ndarray, levels, values) -> None:
    """Every water cell of level levels[m] of a (K, ny, nx) float32 field holds values[m]."""
    wet = ~land_mask()
    for k, v in zip(np.asarray(levels).tolist(), np.asarray(values, np.float64).astype(np.float32)):
        field[k][wet[k]] = v


def level_z(k) -> np.ndarray:
    """The T depth gdept_1d[k]: at a T point of level k every TS2 weight is 0."""
    return np.asarray(t_axes()[2])[np.asarray(k)]


def const_nsub(n: int = 1) -> np.ndarray:
    m = mesh()
    return np.full(m.nlev.shape, n, np.int32)


class Larvae:
    """n larvae of one test: position arrays, KELP status arrays, ids and a hand-built BiologySoA (slot = row)."""

    def __init__(self, lon, lat, z, bsoa, pid=None, status=ALIVE):
        n = len(lon)
        self.lon = np.asarray(lon, np.float64).copy()
        self.lat = np.asarray(lat, np.float64).copy()
        self.z = np.asarray(z, np.float64).copy()
        self.status = np.full(n, status, np.int8)
        self.reason = np.zeros(n, np.int8)
        self.pid = np.arange(n, dtype=np.int64) if pid is None else np.asarray(pid, np.int64).copy()
        self.bsoa = bsoa
        self.slots = np.arange(n, dtype=np.int64)

    @classmethod
    def in_column(cls, j, i, z, bsoa, pid=None):
        X, Y, _ = t_axes()
        lon, lat = X[i], Y[j]                                     # the T point: horizontal TS2 weights 0
        z = np.asarray(z, np.float64)
        return cls(np.full(len(z), lon), np.full(len(z), lat), z, bsoa, pid)


class Run:
    """One biology configuration advanced step by step through the contract's `bio_apply` (CPU twin).

    constants = biology_constants(settings, dt) (the host conversions, BC1); tracer = one RecordTracer (mode A, the same
    object for both brackets); kz = (KzRecord_a, KzRecord_b) in file mode or None (then `nsub` int32 (ny, nx) is passed);
    sun = SunTable or None (clock mode)."""

    def __init__(self, st: bi.BiologySettings, dt: float, larvae: Larvae, tracer=None, kz=None, nsub=None, sun=None):
        self.st, self.dt, self.lv, self.kz, self.sun = st, float(dt), larvae, kz, sun
        self.constants = bi.biology_constants(st, dt)
        self.tracer = tracer
        self.nsub = None if kz is not None else (nsub if nsub is not None else const_nsub(1))     # RW4: constant mode
        self.n_done = 0

    def scalars(self, step_i, t0=0.0, day_flag=1, ia=0, ib=0, alpha=0.0, mode=0):
        return bi.BioStepScalars(t_end=t0 + (step_i + 1) * self.dt, idx_a=ia, idx_b=ib, alpha_end=alpha,
                                 beta_end=1.0 - alpha, mode_end=mode, step_i=step_i, day_flag=day_flag)

    def step(self, step_i=None, **kw):
        lv = self.lv
        step_i = self.n_done if step_i is None else step_i
        sc = self.scalars(step_i, **kw)
        ka, kb = (self.kz if self.kz is not None else (None, None))
        z, status, reason = bi.bio_apply(smesh(), lv.bsoa, lv.slots, lv.pid, lv.lon, lv.lat, lv.z, lv.status, lv.reason,
                                         self.tracer, self.tracer, ka, kb, self.nsub, self.sun, self.constants, sc)
        lv.z, lv.status, lv.reason = z, status, reason
        self.n_done += 1
        return z


def snapshot(lv: Larvae) -> dict:
    b = lv.bsoa
    return {"z": lv.z.copy(), "status": lv.status.copy(), "reason": lv.reason.copy(), "stage": b.bio_stage.copy(),
            "cause": b.bio_cause.copy(), "age": b.bio_age_steps.copy(), "stage_steps": b.bio_stage_steps.copy(),
            "length": b.bio_length.copy(), "out": b.bio_out_steps.copy()}


def bits(a) -> np.ndarray:
    a = np.ascontiguousarray(a)
    return a.view(np.uint64) if a.dtype == np.float64 else a


def same_bits(a, b) -> bool:
    """Bitwise equality of two arrays (float64 as uint64; NaN == NaN by bit pattern, MB3)."""
    a, b = np.asarray(a), np.asarray(b)
    return a.shape == b.shape and a.dtype == b.dtype and bool(np.array_equal(bits(a), bits(b)))


# ---------------------------------------------------------------------------------------------- RNG reference (RW5)
_GAMMA = np.uint64(0x9E3779B97F4A7C15)
_MUL1 = np.uint64(0xBF58476D1CE4E5B9)
_MUL2 = np.uint64(0x94D049BB133111EB)


def sm_np(x: np.ndarray) -> np.ndarray:
    """One SplitMix64 round on a uint64 array (Vigna; the `sm` of MERGE_SPEC v1.15 G1; array ops wrap silently)."""
    x = x + _GAMMA
    x = (x ^ (x >> np.uint64(30))) * _MUL1
    x = (x ^ (x >> np.uint64(27))) * _MUL2
    return x ^ (x >> np.uint64(31))


def hash_chain(seed: int, pid, step_i: int, component: int = 16) -> np.ndarray:
    """G1 chain of (seed, 0, particle_id, step_i, component), each key cast to uint64 first (G2)."""
    pid = np.asarray(pid, np.int64).astype(np.uint64)
    h = np.full(pid.shape, np.uint64(seed), np.uint64)
    for k in (np.zeros_like(pid), pid, np.full_like(pid, np.uint64(step_i)), np.full_like(pid, np.uint64(component))):
        h = sm_np(h ^ k)
    return h


def sub_draw(h: np.ndarray, j: int) -> np.ndarray:
    """R_j of RW5: h_j = sm(h ^ j); u = G3's u1 (exact); R = 2u - 1."""
    hj = sm_np(h ^ np.uint64(j))
    u = ((hj >> np.uint64(32)) & np.uint64(0xFFFFFFFF)).astype(np.float64) * 2.0 ** -32 + 2.0 ** -33
    return 2.0 * u - 1.0


# ---------------------------------------------------------------------------------------------- fold and walk reference
#: RW6 (decided, D-276 Q3, v1.97): fold(z) = z unchanged (no arithmetic) if 0 <= z <= H_e, else the literal formula. ONE reading now;
#: the "literal for every z" reading is no longer accepted (it is not the identity in range). `fold_literal` stays as the
#: out-of-range reference.
FOLD_VARIANTS = ("shortcut",)


def fold_literal(z: np.ndarray, H: float) -> np.ndarray:
    z = np.asarray(z, np.float64)
    if H == 0.0:
        return np.zeros_like(z)
    m = np.fmod(np.abs(z), 2.0 * H)
    return H - np.abs(m - H)


def fold(z: np.ndarray, H: float, variant: str) -> np.ndarray:
    out = fold_literal(z, H)
    if variant == "shortcut":
        inr = (z >= 0.0) & (z <= H)
        out = np.where(inr, z, out)
    return out


class Profile:
    """The K(z), K'(z) of one column from its record(s) (KZ4, KZ5, KZ6): W depths z_w (nlev+1,), K at the W points
    (nlev+1,) with K_nlev = 0.0, each K_k the bracket blend of TS3 before KZ5 (A / B / BLEND, float32 widened first)."""

    def __init__(self, j, i, kz_a, kz_b=None, mode=0, alpha=0.0):
        m = mesh()
        nl = int(m.nlev[j, i])
        self.nlev = nl
        self.H = float(m.zw[nl - 1] + m.e3b[j, i])
        self.zw = np.append(m.zw[:nl], self.H)
        a = np.asarray(kz_a[:nl, j, i], np.float32).astype(np.float64)
        if mode == 0 or kz_b is None:
            k = a
        else:
            b = np.asarray(kz_b[:nl, j, i], np.float32).astype(np.float64)
            k = b if mode == 1 else (1.0 - alpha) * a + alpha * b      # rn(rn(beta*xA) + rn(alpha*xB)), beta = 1 - alpha
        self.K = np.append(k, 0.0)
        self.slope = (self.K[1:] - self.K[:-1]) / (self.zw[1:] - self.zw[:-1])

    def layer(self, z):
        return np.clip(np.searchsorted(self.zw, z, side="right") - 1, 0, self.nlev - 1)

    def kp(self, z):
        return self.slope[self.layer(z)]

    def k(self, z):
        l = self.layer(z)
        return self.K[l] + (z - self.zw[l]) * self.slope[l]


def walk_step(z, pid, seed, step_i, H, dt_abs, n, variant, profile: Profile | None = None, kc: float = 0.0,
              drift: bool = True):
    """One step of RW1 / RW2 on arrays: n sub-steps, the draws of RW5. profile None: constant K = kc (K' = 0.0).
    drift False is the naive scheme (the K' terms removed), used only by the test of the test."""
    z = np.asarray(z, np.float64).copy()
    h = hash_chain(seed, pid, step_i)
    dts = dt_abs / float(n)
    for j in range(n):
        if profile is None:
            a = np.zeros_like(z)
            kstar = np.full_like(z, kc)
        else:
            a = profile.kp(z) * dts if drift else np.zeros_like(z)
            zstar = fold(z + 0.5 * a, H, variant)
            kstar = profile.k(zstar)
        q = (6.0 * kstar) * dts
        s = np.sqrt(q)
        r = sub_draw(h, j)
        z = fold((z + a) + r * s, H, variant)
    return z


def matches_any_variant(actual, make_ref) -> tuple[bool, dict]:
    """True iff `actual` equals make_ref(variant) bitwise for ONE variant of FOLD_VARIANTS for all elements.
    Returns (ok, {variant: n_mismatches})."""
    res = {}
    for v in FOLD_VARIANTS:
        ref = make_ref(v)
        res[v] = int(np.count_nonzero(bits(np.asarray(actual)) != bits(np.asarray(ref))))
    return min(res.values()) == 0, res


# ---------------------------------------------------------------------------------------------- RW4 reference (sub-steps)
def substeps_reference(kz, abs_dt: float, c_curv: float, c_jump: float, n_max: int) -> tuple[np.ndarray, int]:
    """Python / NumPy reference of RW4 on the whole mesh. kz: (K, ny, nx) cleaned float32 array or a float Kc.
    K_k at the W points of KZ4: in file mode (array) the record's value for k < nlev and K_{nlev} = 0.0; in constant mode
    (float) Kc at EVERY W point of a wet column, the floor point k = nlev included (RW3; changed 2026-12-28, P6-T2s,
    D-309 R1). K'' at the interior W points k = 1 .. nlev-1 (difference of the adjacent
    layer slopes over the mean layer thickness), dt_max = min(c_curv / max|K''|, c_jump * min_k dz_k^2 / max(K_k,
    K_{k+1})), zero denominator = +inf, n = min(n_max, max(1, ceil(abs_dt / dt_max))); dry columns 1."""
    m = mesh()
    K, ny, nx = m.e3t.shape
    nlev = m.nlev.astype(np.int64)
    kk = np.arange(K + 1)[:, None, None]
    H = np.where(nlev > 0, m.zw[np.maximum(nlev - 1, 0)] + m.e3b, 0.0)
    zwc = np.where(kk < nlev[None], m.zw[:, None, None], 0.0)                      # (K+1, ny, nx), W points k < nlev
    zwc = np.where(kk == nlev[None], H[None], zwc)
    if np.isscalar(kz):
        kc = np.where((kk <= nlev[None]) & (nlev[None] > 0), float(kz), 0.0)        # RW3: the floor point too
    else:
        kfull = np.concatenate([np.asarray(kz, np.float32).astype(np.float64), np.zeros((1, ny, nx))], axis=0)
        kc = np.where(kk < nlev[None], kfull, 0.0)                                   # K_{nlev} = 0.0 (and beyond)
    layer = (kk[:-1] < nlev[None])                                                    # layer k valid iff k < nlev
    dz = np.where(layer, zwc[1:] - zwc[:-1], 1.0)
    slope = np.where(layer, (kc[1:] - kc[:-1]) / dz, 0.0)                            # (K, ny, nx)
    kpp_valid = (kk[1:K] >= 1) & (kk[1:K] <= nlev[None] - 1)                         # interior W points 1..nlev-1
    kpp = np.where(kpp_valid, (slope[1:] - slope[:-1]) / (0.5 * (dz[1:] + dz[:-1])), 0.0)
    max_kpp = np.max(np.abs(kpp), axis=0)
    with np.errstate(divide="ignore", invalid="ignore"):
        t_curv = np.where(max_kpp > 0.0, c_curv / max_kpp, np.inf)
        den = np.maximum(kc[:-1], kc[1:])
        jump = np.where(layer & (den > 0.0), dz * dz / den, np.inf)
        t_jump = c_jump * np.min(jump, axis=0)
        dt_max = np.minimum(t_curv, t_jump)
        n = np.where(np.isinf(dt_max), 1, np.ceil(abs_dt / dt_max))
    n = np.minimum(n_max, np.maximum(1, n)).astype(np.int32)
    n = np.where(nlev > 0, n, 1).astype(np.int32)
    capped = int(np.count_nonzero((nlev > 0) & (n == n_max)))
    return n, capped


# ---------------------------------------------------------------------------------------------- F-KZ readers (netCDF4)
def raw_kz(name: str, record: int) -> tuple[np.ndarray, dict]:
    """The stored values of one record of an F-KZ file (masking and scaling off) and the variable's attributes."""
    import netCDF4
    with netCDF4.Dataset(str(KZ_DIR / f"kz_{name}.nc")) as ds:
        v = ds[KZ_VARIABLE]
        v.set_auto_maskandscale(False)
        raw = np.array(v[record], np.float32)
        attrs = {a: v.getncattr(a) for a in v.ncattrs()}
    return raw, attrs


def expected_clean(name: str, record: int) -> np.ndarray:
    return np.load(KZ_DIR / f"kz_expected_{name}.npy", mmap_mode="r")[record]


def clean_reference(raw: np.ndarray, attrs: dict) -> tuple[np.ndarray, tuple[int, int, int]]:
    """KZ3 by an independent path: fill / missing / NaN -> 0.0 (land), finite < 0 -> 0.0, others unchanged; counts of
    land, negative, outside valid_min / valid_max / valid_range (not applied)."""
    fills = [np.float32(attrs[k]) for k in ("_FillValue", "missing_value") if k in attrs]
    land = np.isnan(raw)
    for f in fills:
        land |= raw == f
    neg = np.isfinite(raw) & (raw < 0) & ~land
    out = raw.copy()
    out[land | neg] = np.float32(0.0)
    keep = ~(land | neg)
    outside = np.zeros(raw.shape, bool)
    if "valid_min" in attrs:
        outside |= raw < np.float32(attrs["valid_min"])
    if "valid_max" in attrs:
        outside |= raw > np.float32(attrs["valid_max"])
    if "valid_range" in attrs:
        lo, hi = attrs["valid_range"]
        outside |= (raw < np.float32(lo)) | (raw > np.float32(hi))
    return out, (int(land.sum()), int(neg.sum()), int(np.count_nonzero(outside & np.isfinite(raw) & keep)))


# ---------------------------------------------------------------------------------------------- growth reference (GR1)
def growth_recursion(L0: float, temps, c1: float, c2: float, t_thres: float, dt_days: float) -> list:
    """GR1 in Python floats, one IEEE operation each, in the contract's order. temps: iterable of T per step."""
    out, L = [], float(L0)
    for T in temps:
        teff = max(float(T), t_thres)
        r = c1 + c2 * teff
        L = L + r * dt_days
        out.append(L)
    return out


# =============================================================================================== P6-T2b additions (DRAFT)
# G6.6 (BC1-BC3, WB1, WB2, BO1-BO8, RC1-RC6) and G6.1 temperature config (TS1). Helpers only: no assert / pytest.fail /
# pytest.skip here (an AssertionError outside a test file is classified "other"); every biology number is a test input.
import json                                                         # noqa: E402
import os                                                           # noqa: E402
import subprocess                                                   # noqa: E402

RUN_CONFIG_ENV = "PARCELS_KELP_CONFIG"
DT_S = 1200.0                                                       # test input: the step of every run test, s
ORACLE_READ = REPO / "tests" / "contract" / "output" / "scripts" / "oracle_read.py"    # O10 dump script (read only)

#: Keys a `[biology]` table must hold in the clock / constant mode of BASE_SETTINGS (BC1: required, no default for any
#: number). The four enum keys with a default are listed apart.
DEFAULTED_KEYS = ("lethal_class_by", "migration_depth_by", "daynight_mode", "kz_source")


def w10_temperature_file() -> str:
    """The W10 grid_T crop (votemper, records 0..10), a read-only input of the run tests."""
    return str(p2lib.W10["T"])


def bio_table(**over) -> dict:
    """A valid `[biology]` table as a plain dict (what a TOML file holds), the contract's clock mode with constant Kz,
    from BASE_SETTINGS: keys whose value is None or an empty list are omitted (not used by the mode), scalars given
    for n = 1 lists. `over` overrides keys; a key given as None is removed (so a test can omit any key)."""
    d = {}
    for k, v in BASE_SETTINGS.items():
        if v is None or (isinstance(v, tuple) and len(v) == 0):
            continue
        d[k] = v[0] if isinstance(v, tuple) and len(v) == 1 else (list(v) if isinstance(v, tuple) else v)
    d["temperature_file"] = w10_temperature_file()
    d.update(over)
    return {k: v for k, v in d.items() if v is not None}


def _toml_value(v) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, int):
        return repr(v)
    if isinstance(v, float):
        return "inf" if v == INF else "-inf" if v == -INF else "nan" if v != v else repr(v)
    if isinstance(v, str):
        return json.dumps(v)
    if isinstance(v, (list, tuple)):
        return "[" + ", ".join(_toml_value(x) for x in v) + "]"
    raise TypeError(f"cannot write {type(v).__name__} as TOML")


def toml_text(top: dict | None = None, biology: dict | None = None) -> str:
    """TOML text: the top-level keys of `top`, then a `[biology]` table when `biology` is not None."""
    lines = [f"{k} = {_toml_value(v)}" for k, v in (top or {}).items()]
    if biology is not None:
        lines.append("[biology]")
        lines += [f"{k} = {_toml_value(v)}" for k, v in biology.items()]
    return "\n".join(lines) + "\n"


def write_run_config(path, biology: dict | None = None, **top) -> Path:
    """A run-config TOML at `path` with the explicit WD5 pair (continuity + fixw) and mesh_path, `top` overriding or adding
    top-level keys, and a `[biology]` table when `biology` is given. Returns the path."""
    keys = {"mesh_path": str(p2lib.PERU_MESH), "w_source": "continuity", "w_surface": "fixw"}
    keys.update(top)
    Path(path).write_text(toml_text(keys, biology))
    return Path(path)


def bio_pset(n=8, t_release=None, fieldset=None):
    """A ParticleSet of the first n rows of the G2.1 release set (main subset, float64), default Particle; t_release: None or
    an array of release times in s (one per particle)."""
    import parcels
    rel = p2lib.release_set()[:n]
    kw = {}
    if t_release is not None:
        kw["t"] = np.asarray(t_release, np.float64).astype("timedelta64[s]")
    return parcels.ParticleSet(fieldset=fieldset if fieldset is not None else p2lib.shared_fieldset(),
                               x=rel[:, 0].copy(), y=rel[:, 1].copy(), z=rel[:, 2].copy(), **kw)


def run_kelp(pset, config, steps, out=None, outputdt=DT_S, dt=DT_S):
    """`steps` steps of `dt` on the KELP path with PARCELS_KELP_CONFIG = config (a path), an optional ParticleFile at out."""
    import parcels
    import parcels.kelp.run.interfaces as ri
    pfile = None
    if out is not None:
        pfile = parcels.ParticleFile(str(out), outputdt=float(outputdt), mode="w")
    with p2lib.kelp_env(config=config):
        pset.execute([ri.AdvectionRK4_3D_KELP], dt=dt, runtime=float(steps) * abs(dt), output_file=pfile,
                     verbose_progress=False)
    return pfile


def read_pq(path):
    """(schema, {column: np.ndarray}) of a parquet file; (None, {}) if it does not exist."""
    import pyarrow.parquet as pq
    if not Path(path).exists():
        return None, {}
    t = pq.read_table(str(path))
    return t.schema, {n: t.column(n).to_numpy() for n in t.column_names}


def schema_meta(schema) -> dict:
    return {k.decode(): v.decode() for k, v in (schema.metadata or {}).items()}


def field_meta(schema, name):
    if name not in schema.names:
        return None
    return {k.decode(): v.decode() for k, v in (schema.field(name).metadata or {}).items()}


def oracle_dump(path, out_json) -> dict:
    """O10: dump `path` with stock Parcels in the oracle env (read only); {"ok": False, "error": ...} when it fails."""
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    r = subprocess.run([str(REPO / "orchestra" / "bin" / "run-oracle"), "python", "-I", str(ORACLE_READ), str(path),
                        str(out_json)], cwd=REPO, env=env, capture_output=True, text=True, timeout=1800)
    if Path(out_json).exists():
        return json.loads(Path(out_json).read_text())
    return {"ok": False, "error": (r.stdout + r.stderr)[-2000:]}


def bits32(a) -> np.ndarray:
    return np.ascontiguousarray(a, dtype=np.float32).view(np.uint32)


NAN32_BITS = 0x7FC00000                                             # BO8: the float32 NaN constant
NAN64_BITS = 0x7FF8000000000000                                     # TS4: the float64 NaN constant


# ---------------------------------------------------------------------------------------------- F-T (temperature, P6-T2d)
# Added 2026-12-17 (P6-T2d, additive). F-T rebuilt per MERGE_SPEC v1.93 VG1a (staging, not golden, not frozen). ONE constant
# points the F-T path at the rebuilt folder; the arrays are read only here, never regenerated.
FT_DIR = P6_FIXTURE_ROOT / "temperature_r2"
FT_FILE = FT_DIR / "temperature_f_t.npz"
CB_RELEASE_FILE = FT_DIR / "coastal_bottom_release.npz"
#: Class counts the builder recorded (PROVENANCE.md, build 3); the tests compare the loaded arrays with them.
FT_CLASS_COUNTS = {"W": 11671, "KD1": 426, "KD2": 321, "KD3": 59, "KD4": 265, "KD5": 238, "O": 20}
FT_N_POINTS = 13000
CB_N_POINTS = 2880
POISONS = ("nan", "inf", "fill", "999")                             # VG1a check (5): the four land values, in turn
LAND_999 = 999.0


@functools.cache
def load_ft() -> dict:
    """F-T arrays (13000 points) as a dict of read-only NumPy arrays, plus `names` (class name per point, str array)."""
    with np.load(FT_FILE, allow_pickle=False) as z:
        d = {k: z[k] for k in z.files}
    d["names"] = d["class_names"][d["cls"]]
    d["group_name"] = d["group_names"][d["group"]]
    d["subgroup_name"] = d["subgroup_names"][d["subgroup"]]
    return d


@functools.cache
def load_release() -> dict:
    """The coastal_bottom release table (lon, lat, z, release_time, cls, subgroup, record, t_kelp, t_contract, records)."""
    with np.load(CB_RELEASE_FILE, allow_pickle=False) as z:
        return {k: z[k] for k in z.files}


def class_counts(names) -> dict:
    """{class name: count} over an array of class names, in the contract's order W, KD1-KD5, O (zero counts kept)."""
    names = np.asarray(names)
    return {c: int((names == c).sum()) for c in ("W", "KD1", "KD2", "KD3", "KD4", "KD5", "O")}


@functools.cache
def raw_t(record: int) -> np.ndarray:
    """The raw stored votemper of `record` from the W10 grid_T crop: float32 (K, ny, nx), masking and scaling off. Read only."""
    import netCDF4
    with netCDF4.Dataset(w10_temperature_file()) as d:
        d.set_auto_maskandscale(False)
        return np.asarray(d["votemper"][int(record)], np.float32)


@functools.cache
def t_fill_value() -> np.float32:
    import netCDF4
    with netCDF4.Dataset(w10_temperature_file()) as d:
        return np.float32(d["votemper"].getncattr("_FillValue"))


@functools.cache
def land_mask() -> np.ndarray:
    """(K, ny, nx) bool: the derived mesh's land T cells, k >= nlev[j, i] (every level of an nlev = 0 column, R included)."""
    nlev = mesh().nlev
    k = np.arange(raw_t(0).shape[0])[:, None, None]
    return k >= nlev[None, :, :]


def t_as_read(record: int) -> np.ndarray:
    """What the tracer of `record` holds as read (TS1): the raw values with every land marker (== _FillValue) as NaN, a copy.
    The finite raw values the file holds at rule-4 cells stay (they are land values the rule must not use)."""
    a = raw_t(record).copy()
    a[a == t_fill_value()] = np.nan
    return a


def t_poisoned(record: int, poison: str) -> np.ndarray:
    """A copy of the as-read record in which EVERY land cell (k >= nlev, dry ring and R included) holds the poison:
    "nan", "inf", "fill" (the file's _FillValue) or "999" (999.0)."""
    value = {"nan": np.nan, "inf": np.inf, "fill": float(t_fill_value()), "999": LAND_999}[poison]
    a = t_as_read(record)
    a[land_mask()] = np.float32(value)
    return a


def tracer(record: int, temp: np.ndarray):
    return bi.RecordTracer(record=int(record), temp=temp)


def fk4_mode(idx_a: int, idx_b: int, alpha: float) -> int:
    """FK4's outer rule (TS3): 0 = A if idx_a == idx_b or abs(alpha) < 1e-12, 1 = B if abs(alpha - 1.0) < 1e-12, else 2 = BLEND."""
    if idx_a == idx_b or abs(alpha) < 1.0e-12:
        return 0
    if abs(alpha - 1.0) < 1.0e-12:
        return 1
    return 2


def temp_scalars(idx_a: int, idx_b: int, alpha: float):
    """A BioStepScalars with the TS3 weights of the given bracket and alpha_end (Python floats, as bio_step_scalars writes them)."""
    return bi.BioStepScalars(t_end=0.0, idx_a=int(idx_a), idx_b=int(idx_b), alpha_end=float(alpha), beta_end=1.0 - float(alpha),
                             mode_end=fk4_mode(idx_a, idx_b, alpha), step_i=0, day_flag=1)


def twin_temperature(ta, tb, sc, lon, lat, z, elem_end=None) -> np.ndarray:
    return bi.sample_temperature(smesh(), ta, tb, sc, np.asarray(lon, np.float64), np.asarray(lat, np.float64),
                                 np.asarray(z, np.float64), elem_end)


def ts3_reference(xa, xb, alpha: float, mode: int) -> np.ndarray:
    """TS3 as Python float64 expressions: A -> xa, B -> xb, BLEND -> (beta * xa) + (alpha * xb), each operation rounded."""
    xa, xb = np.asarray(xa, np.float64), np.asarray(xb, np.float64)
    if mode == 0:
        return xa.copy()
    if mode == 1:
        return xb.copy()
    return (1.0 - alpha) * xa + alpha * xb


def f64_bits(a) -> np.ndarray:
    return np.ascontiguousarray(a, dtype=np.float64).view(np.uint64)


def release_pset(lon, lat, z, t0=0.0, fieldset=None):
    """A ParticleSet of the given float64 release positions, all released at `t0` s (the run tests of the release table)."""
    import parcels
    n = len(lon)
    return parcels.ParticleSet(fieldset=fieldset if fieldset is not None else p2lib.shared_fieldset(),
                               x=np.asarray(lon, np.float64).copy(), y=np.asarray(lat, np.float64).copy(),
                               z=np.asarray(z, np.float64).copy(),
                               t=np.full(n, t0, np.float64).astype("timedelta64[s]"))


# =============================================================================================== P6-T2t (2026-12-28, D-308)
# Independent references written from MERGE_SPEC v2.02 (TS2, TS3, MB4, GR7, GR8), Python floats, one IEEE operation each.

@functools.cache
def t_axes() -> tuple:
    """TS2's axes (X = glamt[0, :], Y = gphit[:, 0], Z = gdept_1d) as tuples of Python floats, from the derived mesh file."""
    import netCDF4
    with netCDF4.Dataset(str(p2lib.PERU_MESH)) as d:
        d.set_auto_maskandscale(False)
        x = np.asarray(d["glamt"][0, :], np.float64)
        y = np.asarray(d["gphit"][:, 0], np.float64)
        z = np.asarray(d["gdept_1d"][:], np.float64).ravel()
    return tuple(x.tolist()), tuple(y.tolist()), tuple(z.tolist())


def tri_stencil(lon: float, lat: float, z: float, j_e: int, i_e: int) -> tuple:
    """(k0, j0, i0, wx, wy, wz) of TS2 (base indices clipped, weights not clipped)."""
    X, Y, Z = t_axes()
    i0 = i_e - 1 if lon < X[i_e] else i_e
    j0 = j_e - 1 if lat < Y[j_e] else j_e
    k0 = bisect.bisect_right(Z, z) - 1
    i0 = min(max(i0, 0), len(X) - 2)
    j0 = min(max(j0, 0), len(Y) - 2)
    k0 = min(max(k0, 0), len(Z) - 2)
    wx = (lon - X[i0]) / (X[i0 + 1] - X[i0])
    wy = (lat - Y[j0]) / (Y[j0 + 1] - Y[j0])
    wz = (z - Z[k0]) / (Z[k0 + 1] - Z[k0])
    return k0, j0, i0, wx, wy, wz


def tri_value(r: np.ndarray, st: tuple) -> float:
    """TS2's value of one float32 record at a stencil (all eight points read, weight 0 included)."""
    k0, j0, i0, wx, wy, wz = st
    ux, uy, uz = 1.0 - wx, 1.0 - wy, 1.0 - wz
    h = []
    for k in (k0, k0 + 1):
        s = ux * float(r[k, j0, i0]) + wx * float(r[k, j0, i0 + 1])
        n = ux * float(r[k, j0 + 1, i0]) + wx * float(r[k, j0 + 1, i0 + 1])
        h.append(uy * s + wy * n)
    return uz * h[0] + wz * h[1]


def tri_reference(ra, rb, alpha: float, mode: int, lon, lat, z, elem=None) -> np.ndarray:
    """TS2 + TS3 + TS4 per point: the NaN constant for no end element, nlev_e = 0 or a NaN value."""
    lon, lat, z = (np.asarray(a, np.float64) for a in (lon, lat, z))
    elem = np.asarray(sm_find(lon, lat) if elem is None else elem, np.int64)
    ej, nlev = smesh().elem_ji, mesh().nlev
    out = np.full(len(lon), np.uint64(NAN64_BITS).view(np.float64))
    for p in range(len(lon)):
        e = int(elem[p])
        if e < 0:
            continue
        j_e, i_e = int(ej[e, 0]), int(ej[e, 1])
        if nlev[j_e, i_e] == 0:
            continue
        st = tri_stencil(float(lon[p]), float(lat[p]), float(z[p]), j_e, i_e)
        xa = tri_value(ra, st) if mode != 1 else 0.0
        xb = tri_value(rb, st) if mode != 0 else 0.0
        t = xa if mode == 0 else xb if mode == 1 else (1.0 - alpha) * xa + alpha * xb
        if t == t:
            out[p] = t
    return out


def interior_points(n: int, seed: int, record: int = 0) -> tuple:
    """n points (lon, lat, z) in wet elements whose eight TS2 points are water and with z >= Z[0] (no boundary case)."""
    rng = np.random.default_rng(seed)
    sm = smesh()
    m = 6 * n
    e = rng.integers(0, int(sm.n_wet), m)
    cl, cb = np.asarray(sm.corner_lon)[e], np.asarray(sm.corner_lat)[e]
    v, w = rng.integers(0, cl.shape[1], m), rng.random(m) * 0.9
    lon = cl.mean(axis=1) + w * (cl[np.arange(m), v] - cl.mean(axis=1))
    lat = cb.mean(axis=1) + w * (cb[np.arange(m), v] - cb.mean(axis=1))
    ji = np.asarray(sm.elem_ji)[e]
    H = column_depth(ji[:, 0], ji[:, 1])
    z0 = t_axes()[2][0]
    z = z0 + rng.random(m) * np.maximum(H - z0, 0.0)
    r = t_as_read(record)
    ref = tri_reference(r, r, 0.0, 0, lon, lat, z)
    keep = np.nonzero(np.isfinite(ref) & (z >= z0))[0][:n]
    return lon[keep], lat[keep], z[keep]


def linear_field() -> np.ndarray:
    """G6.1 temperature_linear: T[k, j, i] = 10 + i/64 + j/64 + k/8, every cell filled, exact in float32."""
    K, ny, nx = mesh().e3t.shape
    k = np.arange(K, dtype=np.float64)[:, None, None]
    j = np.arange(ny, dtype=np.float64)[None, :, None]
    i = np.arange(nx, dtype=np.float64)[None, None, :]
    return (10.0 + i / 64.0 + j / 64.0 + k / 8.0).astype(np.float32)


# ---------------------------------------------------------------------------------------------- eggs (MB4, GR7, GR8)
def _f64(bits_: int) -> float:
    return struct.unpack("<d", struct.pack("<Q", bits_))[0]


_INV_LN2, _LN2_HI, _LN2_LO = _f64(0x3FF71547652B82FE), _f64(0x3FE62E42FEE00000), _f64(0x3DEA39EF35793C76)


def bio_exp_ref(x: float) -> float:
    """MB4's shared exp, from the row's text."""
    y = x * _INV_LN2
    n = math.trunc(y + 0.5) if y >= 0.0 else math.trunc(y - 0.5)
    r = (x - n * _LN2_HI) - n * _LN2_LO
    p = 1 / math.factorial(13)
    for k in range(12, -1, -1):
        p = p * r + 1 / math.factorial(k)
    for _ in range(abs(n)):
        p = p * 2.0 if n > 0 else p * 0.5
    return p


def egg_host(st, dt: float) -> tuple:
    """(b, f0) of GR7's host part."""
    a, c, d, i = st.egg_duration_a, st.egg_duration_c, st.egg_duration_d, st.egg_duration_i
    e0 = a * math.exp(-(c * i)) * i ** d
    return float(st.egg_duration_b_per_degc), (abs(dt) / 3600.0) / e0


def egg_duration_h(T: float, a=4.1544, b=0.038, c=0.0715, d=1.6558, i=11.0) -> float:
    """D(T) in hours as D-308 writes it."""
    return a * math.exp(-(b * T + c * i)) * i ** d


def egg_recursion(temps, st, dt: float):
    """Per step (column, stage, stage_steps, out_steps, cause) of one egg released with column +0.0: BS8's order (age, lethal
    check, then development / hatching with that step's growth, or growth), GR1-GR5, GR8, LT1-LT3."""
    b, f0 = egg_host(st, dt)
    cold, warm = st.lethal_cold_degc[0], st.lethal_warm_degc[0]
    d_steps = math.ceil(st.lethal_exposure_hours * 3600.0 / abs(dt))
    dt_d = abs(dt) / 86400.0
    col, stage, sst, outs, cause = 0.0, 1, 0, 0, 0
    for T in temps:
        T = float(T)
        if stage > 0:
            sst += 1
            outs = outs + 1 if (T < cold or T > warm) else 0
            if outs > 0 and outs >= d_steps:
                stage, cause = 0, 1
            else:
                grow = stage > 1
                if stage == 1:
                    col = col - f0 * bio_exp_ref(b * T)
                    if col <= -1.0:
                        col, grow = st.length_hatch_mm, True
                if grow:
                    rate = st.growth_c1_mm_per_day + st.growth_c2_mm_per_day_per_degc * max(T, st.growth_t_thres_degc)
                    col = col + rate * dt_d
                    new = 2 if col < st.length_feeding_mm else 3
                    if new != stage:
                        stage, sst = new, 0
        yield col, stage, sst, outs, cause
