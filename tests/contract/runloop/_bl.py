"""Helpers of the built-in lifetime tests (P5b G3.1b in the runloop suite, G4.2d in the stream suite; MERGE_SPEC v1.79 BL1-BL11, tolerances.yaml
P5b.G3.1b / P5b.G4.2d). Owner: test-engineer (P5-T4k). Written from the contract and the public interfaces only.

RULES OF THIS MODULE (tests/contract/conftest.py classify_failure, MERGE_SPEC v1.37 E5), as _rl.py:
  * no assert / pytest.fail / pytest.skip here: an AssertionError raised outside a tests/contract/**/test_*.py file is classified "other" (a test
    defect). Helpers return data or lists of problems; the test files assert.
  * interfaces are imported with plain imports, never importorskip; nothing here imports an implementation module. `lifetime_s` is passed ONLY as a key
    of the run config TOML file (v1.25 C2), never as a `KelpRunConfig` field, so this module imports with or without the field in the dataclass.
  * fixtures are read through p2lib / _rl; nothing is regenerated.

The scenarios (MERGE_SPEC v1.79 BL10), all on W10, |dt| = 1200 s, one day = 72 steps, 6 days = 432 steps:
  A   the SL8-like set: 100 per day at days 0..5 (ids 0..599), the F-E S3 particle at t = 0 (id 600, leaves the box), one R31 start (id 601, lat NaN,
      released at day 1), one `add` of 50 for day 4 (ids 602..651) at day 3 (boundary 216); T = 2 days; capacity = CS1's C_min (season_capacity, margin 0)
  A1  as A with capacity C_min - 1: both runs raise the same SL5 ValueError at the same step
  B   as A, T = 2 days + 0.5 s (K_T = 145)
  C   as A, T = 600 s (retired in the release step; K_T = 1)
  D   backward from t = 6 days, dt = -1200 s, 100 releases at (6 - k) days, k = 0..5, T = 2 days
  E   as A with a listed user kernel adding 1.0 m to z
  F1  100 particles at t = 0, T = 1 day, one execute call over 2 days: the set empties; F2 the same with T = 2 days
Runs: X = built-in (pclass without `age`, config with lifetime_s = T, kernels [KELP] + L); Y = reference (pclass with Variable age float64 initial 0.0,
kernels [KELP, LifetimeRef(T)] + L, config without the key). Same capacity, releases, add, dt, outputdt, execute segments.
Execute segments (the "plan", boundaries = step_next after a call): every 12 steps (4 h) and single-step calls ending at n_del and n_del + 1 for
every retirement step n_del = r + K_T - 1 of the scenario (BL2), so that the observation after step n_del (boundary n_del + 1) exists for every retirement.
"""
from __future__ import annotations

import contextlib
import functools
import json
import math
import os
import pickle
import tempfile
import warnings
from fractions import Fraction
from pathlib import Path

import numpy as np

import _rl
import p2lib
import parcels
import parcels.kelp.io.interfaces as kio
import parcels.kelp.run.interfaces as ri
from p0lib import REPO

DAY, DT = _rl.DAY, _rl.DT
STEPS_PER_DAY = _rl.STEPS_PER_DAY
OUTPUTDT = 14400.0
SEG = 12                                         # steps of an ordinary execute call (4 h)
CONFIG_ENV = "PARCELS_KELP_CONFIG"
DRIVER = Path(__file__).resolve().parent / "scripts" / "bl_driver.py"
CK_BOUNDARIES = (143, 144)                       # the end of step 142 and of step 143 (BL10 (7))
INFO_PREFIX = "KELP path:"


# ------------------------------------------------------------------------------------------------------------- K_T (BL2), the reference rule
def first_k(T: float, a: float) -> int:
    """The smallest k >= 1 with float64 sum of k copies of a >= T: the direct loop up to 10^6 steps; above, the integer formula checked on both neighbours with
    exact rational arithmetic (a is an integer value, so the float64 partial sums are exact, BL2)."""
    T, a = float(T), float(a)
    if T / a <= 1.0e6:
        s, k = 0.0, 0
        while True:
            k += 1
            s += a
            if s >= T:
                return k
    k = max(1, int(math.ceil(Fraction(T) / Fraction(a))))
    while Fraction(k) * Fraction(a) < Fraction(T):
        k += 1
    while k > 1 and Fraction(k - 1) * Fraction(a) >= Fraction(T):
        k -= 1
    return k


KT_TABLE = [((2505600.0, 1200), 2088), ((2505600.5, 1200), 2089), ((1200.0, 1200), 1), ((600.0, 1200), 1), ((1e-300, 1200), 1),
            ((86400.0, 1200), 72), ((2.0 ** 52, 1), 2 ** 52)]


# ------------------------------------------------------------------------------------------------------------- config files
def toml_number(v) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        if math.isnan(v):
            return "nan"
        if math.isinf(v):
            return "inf" if v > 0 else "-inf"
        return repr(v)
    return json.dumps(v)


def write_cfg(path, lifetime=None, raw=None, **extra) -> Path:
    """The default run config (mesh_path, w_source continuity, w_surface fixw, written explicitly; WD1, WD5) as a TOML file at `path`, plus `lifetime_s = <lifetime>` when
    lifetime is not None (a Python number or str is written as its TOML form; `raw` is a ready TOML right-hand side, e.g. '"29d"'), plus `extra` string keys."""
    lines = [f'mesh_path = "{p2lib.PERU_MESH}"']
    for k, v in {**p2lib.DEFAULT, **extra}.items():
        lines.append(f'{k} = "{v}"')
    if raw is not None:
        lines.append(f"lifetime_s = {raw}")
    elif lifetime is not None:
        lines.append(f"lifetime_s = {toml_number(lifetime)}")
    Path(path).write_text("\n".join(lines) + "\n")
    return Path(path)


# ------------------------------------------------------------------------------------------------------------- kernels
def lifetime_ref(T: float):
    """LifetimeRef(T) of BL10: age = age + abs(dt), then state = Delete (30) where age >= T (bitwise the SL7 idiom for dt > 0)."""
    def LifetimeRef(particles, fieldset):                    # noqa: N802 (Parcels kernel naming)
        particles.age = particles.age + np.abs(particles.dt)
        particles.state = np.where(particles.age >= T, parcels.StatusCode.Delete, particles.state)
    return LifetimeRef


def add_one_metre_z(particles, fieldset):                    # noqa: N802 (Parcels kernel naming; BL3's listed user kernel)
    """+1.0 m in z through `particles.dz` (v1.30 U2; a direct write to `particles.z` is a KernelWarning, which the suite turns into an error)."""
    particles.dz = particles.dz + np.float32(1.0)


# ------------------------------------------------------------------------------------------------------------- the scenarios
def _a_arrays():
    """lon, lat, z, t (s) of scenario A's base set (ids 0..601) and of its added set (50, day 4)."""
    lon, lat, z = _rl.positions(0, 650)
    t = np.repeat(np.arange(6) * DAY, 100)
    s3 = _rl.s3_start()
    sl, sa, sz = (s3[0], s3[1], s3[2]) if s3 is not None else (lon[0], lat[0], z[0])
    bl = np.concatenate([lon[:600], [sl, lon[7]]])
    ba = np.concatenate([lat[:600], [sa, np.nan]])           # id 601: the R31 start (lat NaN)
    bz = np.concatenate([z[:600], [sz, z[7]]])
    bt = np.concatenate([t, [0.0, DAY]])
    add = (lon[600:].copy(), lat[600:].copy(), z[600:].copy(), np.full(50, 4 * DAY))
    return (bl, ba, bz, bt), add


def _capacity(t_rel, T, dt, margin):
    import parcels.gpu.device.interfaces as di
    return int(di.season_capacity(np.asarray(t_rel, np.float64), float(T), float(dt), margin))


@functools.cache
def scenario(name: str) -> dict:
    """The scenario `name` -> dict(name, T, dt, t_start, base (lon, lat, z, t), add (lon, lat, z, t) | None, add_at (boundary), user_z, total, capacity, expect_error,
    single_call)."""
    sc = dict(name=name, dt=DT, t_start=0.0, add=None, add_at=None, user_z=False, total=6 * STEPS_PER_DAY, expect_error=False, single_call=False)
    if name in ("A", "A1", "B", "C", "E"):
        base, add = _a_arrays()
        T = {"A": 2 * DAY, "A1": 2 * DAY, "B": 2 * DAY + 0.5, "C": 600.0, "E": 2 * DAY}[name]
        times = np.concatenate([base[3], add[3]])
        cmin = _capacity(times, T, DT, 0.0)
        cap = {"A": cmin, "A1": cmin - 1}.get(name, _capacity(times, T, DT, 0.25))
        sc.update(T=T, base=base, add=add, add_at=3 * STEPS_PER_DAY, user_z=(name == "E"), capacity=cap, c_min=cmin, expect_error=(name == "A1"))
    elif name == "D":
        lon, lat, z = _rl.positions(0, 600)
        t = (6 - np.repeat(np.arange(6), 100)) * DAY
        sc.update(T=2 * DAY, dt=-DT, t_start=6 * DAY, base=(lon, lat, z, t), capacity=_capacity(t - 6 * DAY, 2 * DAY, -DT, 0.25))
    elif name in ("F1", "F2"):
        lon, lat, z = _rl.positions(0, 100)
        T = DAY if name == "F1" else 2 * DAY
        sc.update(T=T, base=(lon, lat, z, np.zeros(100)), total=2 * STEPS_PER_DAY, single_call=True, capacity=_capacity(np.zeros(100), T, DT, 0.25))
    else:
        raise KeyError(name)
    return sc


def release_steps(sc) -> np.ndarray:
    """r = (t_release - t_run_start) / dt for every particle of the scenario (SL2), float64 exact integers."""
    times = [sc["base"][3]] + ([sc["add"][3]] if sc["add"] is not None else [])
    return (np.concatenate(times) - sc["t_start"]) / sc["dt"]


def retirement_steps_expected(sc) -> np.ndarray:
    """n_del = r + K_T - 1 per particle (BL2)."""
    return release_steps(sc) + first_k(sc["T"], abs(sc["dt"])) - 1


def plan(sc) -> list[int]:
    """The boundaries of the scenario's execute calls (see the module docstring)."""
    total = sc["total"]
    if sc["single_call"]:
        return [total]
    b = set(range(SEG, total + 1, SEG)) | {total}
    for n in np.unique(retirement_steps_expected(sc)):
        for k in (0, 1):
            if 0 < int(n) + k <= total:
                b.add(int(n) + k)
    if sc["add_at"] is not None:
        b.add(sc["add_at"])
    return sorted(b)


# ------------------------------------------------------------------------------------------------------------- building and resuming sets
def pclass_of(mode: str):
    return _rl.AGE if mode == "reference" else parcels.Particle


def kernels_of(sc, mode: str) -> list:
    ks = [ri.AdvectionRK4_3D_KELP]
    if mode == "reference":
        ks.append(lifetime_ref(sc["T"]))
    if sc["user_z"]:
        ks.append(add_one_metre_z)
    return ks


def build_set(fs, sc, mode: str):
    lon, lat, z, t = sc["base"]
    return _rl.make_set(fs, lon, lat, z, t, pclass_of(mode))


def build_added(fs, sc, mode: str):
    if sc["add"] is None:
        return None
    lon, lat, z, t = sc["add"]
    return _rl.make_set(fs, lon, lat, z, t, pclass_of(mode))


@contextlib.contextmanager
def run_env_of(workdir, sc, mode: str, with_key: bool = True):
    """PARCELS_KELP_CONFIG (the default file, continuity + fixw; lifetime_s = T only for the built-in run and with_key) and PARCELS_KELP_CAPACITY = the scenario's capacity."""
    cfg = write_cfg(Path(workdir) / f"cfg_{mode}.toml", lifetime=sc["T"] if (mode == "builtin" and with_key) else None)
    with p2lib.kelp_env(config=cfg), _rl.capacity_env(sc["capacity"]):
        yield cfg


# ------------------------------------------------------------------------------------------------------------- observation
def dump_of(pset) -> dict:
    """_rl.state_dump without `age` (the one column the built-in run does not have) and without the record builds: soa__*, pdata__*, pos64__*, queue__*,
    clock_f8, clock_i8, and "pdata_order" as a list of names without age."""
    d = _rl.state_dump(pset)
    d.pop("pdata__age", None)
    d.pop("builds", None)
    order = [k for k in json.loads(str(d.pop("pdata_order"))) if k != "age"]
    d["pdata_order"] = order
    return d


def run_plan(pset, added, sc, mode: str, workdir, b_from: int = 0, b_to: int | None = None, tag: str = "run", ckpt_at: int | None = None,
             ckpt_path=None, fs=None) -> dict:
    """Execute the scenario's calls with boundaries in (b_from, b_to] on `pset` (a fresh set at b_from = 0, a resumed one otherwise), one ParticleFile per call
    (outputdt 4 h, mode "w"), observing after every call. `added` is added at boundary sc["add_at"] (when the run passes it).
    -> {"records": [{"b", "dump", "ret", "rows", "schema"}], "error": None or {"type", "msg", "step_next", "b"}, "t_calls"}.
    Observation of record b_from itself is included for a resumed set (the state at the checkpoint). A ValueError of a run with sc["expect_error"] is returned in
    "error"; any other exception propagates."""
    bounds = [b for b in plan(sc) if b > b_from and (b_to is None or b <= b_to)]
    kernels = kernels_of(sc, mode)
    records, err = [], None
    outdir = Path(workdir) / f"out_{tag}"
    outdir.mkdir(parents=True, exist_ok=True)
    if b_from > 0:
        records.append({"b": b_from, "dump": dump_of(pset), "ret": None, "rows": None, "schema": None})
    prev = b_from
    # D-219: the warnings of the run are recorded (category name, message text, in order), not raised: the pyproject filterwarnings = error would abort the run at
    # the first one (the stock ParticleSetWarning of _warn_outputdt_release_desync). The tests assert the built-in and the reference run raised the same list.
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        for b in bounds:
            if added is not None and sc["add_at"] is not None and prev == sc["add_at"] and b_from <= sc["add_at"]:
                pset.add(added)
            pf = parcels.ParticleFile(outdir / f"call_{prev:04d}_{b:04d}.parquet", outputdt=OUTPUTDT, mode="w")
            try:
                ret = pset.execute(kernels, dt=sc["dt"], runtime=float(b - prev) * abs(sc["dt"]), output_file=pf, verbose_progress=False)
            except ValueError as e:
                if not sc["expect_error"]:
                    raise
                err = {"type": type(e).__name__, "msg": str(e), "step_next": int(kio.kelp_run_clock(pset).step_next), "b": b, "prev": prev}
                break
            if Path(pf.path).exists():
                schema, groups = _rl.read_groups(pf.path)
            else:                                        # an empty set writes no file (the loop of execute does not run)
                schema, groups = None, False
            records.append({"b": b, "dump": dump_of(pset), "ret": ret, "rows": groups, "schema": schema})
            prev = b
            if ckpt_at is not None and b == ckpt_at:
                kio.write_checkpoint(pset, ckpt_path, overwrite=True)
                break
    return {"records": records, "error": err, "warnings": [(w.category.__name__, str(w.message)) for w in caught]}


def run_scenario(fs, sc, mode: str, workdir, tag: str | None = None) -> dict:
    """One whole unbroken run of scenario sc in this process (fresh set)."""
    tag = tag or f"{sc['name']}_{mode}"
    with run_env_of(workdir, sc, mode):
        pset = build_set(fs, sc, mode)
        added = build_added(fs, sc, mode)
        out = run_plan(pset, added, sc, mode, workdir, tag=tag)
        out["pset"] = pset
    return out


# ------------------------------------------------------------------------------------------------------------- derived facts
def boundary_of(r) -> int:
    """The boundary an observation was made at: the clock's step_next after the call (a call over an emptied set returns before its planned boundary)."""
    return int(r["dump"]["clock_i8"][0])


def retirement_b(records) -> dict:
    """particle_id -> the first boundary (step_next after the call) at which its slot is RETIRED (the step after which: boundary - 1), from the observed SoA."""
    out = {}
    for r in records:
        d = r["dump"]
        ids, st = d["soa__particle_id"], d["soa__slot_state"]
        for i in ids[(st == ri.SlotState.RETIRED) & (ids >= 0)]:
            out.setdefault(int(i), boundary_of(r))
    return out


def release_by_id(records) -> dict:
    """particle_id -> t_release (s) from the SoA of every record (the first sighting)."""
    out = {}
    for r in records:
        d = r["dump"]
        ids, tr = d["soa__particle_id"], d["soa__t_release"]
        for i, t in zip(ids[ids >= 0], tr[ids >= 0]):
            out.setdefault(int(i), float(t))
    return out


def expected_retirement_problems(sc, records) -> list[str]:
    """BL2 / retirement_step: per particle_id seen, the step after which its slot is RETIRED == r + K_T - 1 (None expected where that step is past the run)."""
    k_t = first_k(sc["T"], abs(sc["dt"]))
    got = retirement_b(records)
    rel = release_by_id(records)
    out = []
    last_b = boundary_of(records[-1]) if records else 0
    for pid, t in sorted(rel.items()):
        r = int(round((t - sc["t_start"]) / sc["dt"]))
        n_del = r + k_t - 1
        if n_del + 1 > last_b:
            if pid in got:
                out.append(f"id {pid}: retired after step {got[pid] - 1}, expected not before the end of the run (n_del = {n_del})")
        elif pid not in got:
            out.append(f"id {pid} (r = {r}): never seen RETIRED, expected after step {n_del}")
        elif got[pid] - 1 != n_del:
            out.append(f"id {pid} (r = {r}): RETIRED after step {got[pid] - 1}, expected {n_del} (K_T = {k_t})")
    return out


# ------------------------------------------------------------------------------------------------------------- the comparison (BL10 (1)-(6))
def _same(a, b) -> bool:
    a, b = np.ascontiguousarray(a), np.ascontiguousarray(b)
    return a.dtype == b.dtype and a.shape == b.shape and a.tobytes() == b.tobytes()


def dump_problems(da, db, label) -> list[str]:
    """BL10 (1)-(3): every member of two dumps (dump_of) bit for bit (NaN by pattern): SoA columns of every slot, Parcels' particle data (no age) in order,
    _pos64, the clock, the queue."""
    out = []
    if da["pdata_order"] != db["pdata_order"]:
        out.append(f"{label}: Parcels data arrays {da['pdata_order']} != {db['pdata_order']}")
    for k in sorted(set(da) | set(db)):
        if k == "pdata_order":
            continue
        if k not in da or k not in db:
            out.append(f"{label}: {k} missing on one side")
        elif not _same(da[k], db[k]):
            n = ""
            if da[k].shape == db[k].shape and da[k].ndim >= 1 and da[k].dtype == db[k].dtype:
                va = np.ascontiguousarray(da[k]).reshape(len(da[k]), -1).view(np.uint8) if da[k].size else None
                vb = np.ascontiguousarray(db[k]).reshape(len(db[k]), -1).view(np.uint8) if db[k].size else None
                if va is not None and vb is not None:
                    n = f" ({int((va != vb).any(axis=1).sum())} rows)"
            out.append(f"{label}: {k} differs{n}")
    return out


def rows_problems(ga, gb, sa, sb, label) -> list[str]:
    """BL10 (4): the output rows of one call: the same row groups, columns (every column except age), types, values and row order, bit for bit."""
    if ga is None and gb is None:
        return []
    out = []
    na = [n for n, _ in sa if n != "age"]
    nb = [n for n, _ in sb if n != "age"]
    if na != nb or [t for n, t in sa if n != "age"] != [t for n, t in sb if n != "age"]:
        return [f"{label}: output columns / types differ: {na} vs {nb}"]
    if len(ga) != len(gb):
        return [f"{label}: {len(ga)} row groups vs {len(gb)}"]
    for i, (x, y) in enumerate(zip(ga, gb)):
        for n in na:
            if not _same(x[n], y[n]):
                out.append(f"{label}: row group {i}, column {n} differs")
    return out


def run_problems(rx, ry, label, b_min: int = 0, compare_warnings: bool = True) -> list[str]:
    """BL10 (1)-(6) of two runs X and Y (run_plan results): at every observed boundary the dumps (1)-(3), the output rows (4) of every call, the retirement
    boundary per particle_id (5) and the value each execute call returned (6); the errors of an expect_error run equal; the warnings the two runs raised
    (category name and text, in order, D-219) equal (compare_warnings False only for two runs that did not execute the same calls, e.g. unbroken vs resumed).
    Returns problems (at most ~30)."""
    out = []
    if compare_warnings and "warnings" in rx and "warnings" in ry and list(rx["warnings"]) != list(ry["warnings"]):
        out.append(f"{label}: the runs raised different warnings: {list(rx['warnings'])[:5]!r} vs {list(ry['warnings'])[:5]!r}")
    ex, ey = rx["error"], ry["error"]
    if (ex is None) != (ey is None):
        return [f"{label}: one run raised ({ex or ey}), the other did not"]
    if ex is not None:
        for k in ("type", "msg", "step_next", "b"):
            if ex[k] != ey[k]:
                out.append(f"{label}: the raised error differs in {k}: {ex[k]!r} vs {ey[k]!r}")
    ax = [r for r in rx["records"] if r["b"] >= b_min]
    ay = [r for r in ry["records"] if r["b"] >= b_min]
    if [r["b"] for r in ax] != [r["b"] for r in ay]:
        return out + [f"{label}: observed boundaries differ"]
    for a, b in zip(ax, ay):
        out += dump_problems(a["dump"], b["dump"], f"{label} b={a['b']}")
        if a["ret"] != b["ret"]:
            out.append(f"{label} b={a['b']}: execute returned {a['ret']!r} vs {b['ret']!r}")
        if a["rows"] is not None and b["rows"] is not None:       # the state at a resume point has no rows; False: the call wrote no file (empty set)
            if (a["rows"] is False) != (b["rows"] is False):
                out.append(f"{label} b={a['b']}: one run wrote an output file for this call, the other did not")
            elif a["rows"] is not False:
                out += rows_problems(a["rows"], b["rows"], a["schema"], b["schema"], f"{label} b={a['b']}")
        if len(out) > 30:
            return out[:30] + ["... (more)"]
    rb_x = {k: v for k, v in retirement_b(ax).items()}
    rb_y = {k: v for k, v in retirement_b(ay).items()}
    if rb_x != rb_y:
        bad = sorted(k for k in set(rb_x) | set(rb_y) if rb_x.get(k) != rb_y.get(k))
        out.append(f"{label}: retirement boundary differs for {len(bad)} ids, e.g. {[(k, rb_x.get(k), rb_y.get(k)) for k in bad[:5]]}")
    return out[:30]


# ------------------------------------------------------------------------------------------------------------- caching that keeps exceptions
class _Raised:
    def __init__(self, exc):
        self.exc = exc


def cached(fn):
    """functools.cache that also remembers an exception (a failing run is not repeated by every test that asks for it); the exception is re-raised."""
    store: dict = {}

    @functools.wraps(fn)
    def wrapper(*a):
        if a not in store:
            try:
                store[a] = fn(*a)
            except BaseException as e:                       # noqa: BLE001 (stored only to be re-raised)
                store[a] = _Raised(e)
        r = store[a]
        if isinstance(r, _Raised):
            raise r.exc
        return r

    wrapper.cache_clear = store.clear
    return wrapper


# ------------------------------------------------------------------------------------------------------------- driver subprocess (CK13: a new process)
def driver_cmd(args) -> list[str]:
    return [str(REPO / "orchestra" / "bin" / "run"), "python", str(DRIVER), *[str(a) for a in args]]


def child_env(device: str | None = None) -> dict:
    env = {k: v for k, v in os.environ.items() if not k.startswith("PARCELS_KELP_")}
    if device is not None:
        env["PARCELS_KELP_DEVICE"] = device
    return env


def load_result(path) -> dict | None:
    p = Path(path)
    if not p.exists():
        return None
    with open(p, "rb") as f:
        return pickle.load(f)                                # a file this test suite's own driver wrote


def scratch(name: str) -> Path:
    return _rl.scratch(name)


def tmp_dir():
    return tempfile.TemporaryDirectory()
