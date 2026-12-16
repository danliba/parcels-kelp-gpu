"""Helpers of the runloop suite (G3.1, G3.3; MERGE_SPEC v1.33-v1.36, v1.44). Owner: test-engineer (P3-T4a).

RULES OF THIS MODULE (tests/contract/conftest.py classify_failure, MERGE_SPEC v1.37 E5):
  * no assert / pytest.fail / pytest.skip here: an AssertionError raised outside a tests/contract/**/test_*.py file is
    classified "other" (a test defect). Helpers return data; the test files assert.
  * the interfaces are imported with plain imports (v1.27 binding rules), never importorskip.
  * nothing here imports an implementation module (parcels.kelp.io._io, parcels.kelp.run._run) or kelp; nothing starts
    tests/check.py (MP3). Fixtures are read through p2lib; nothing is regenerated.

Scenario facts (MERGE_SPEC v1.33 SL8; dt = 1200 s, one day = 72 steps = the lookahead L, SL2):
  * "SL8 scenario": 600 particles, 100 per day released at days 0..5 (ids 0..599 in one set), one `add` of 50 particles
    (ids 600..649, release time day 4) between execute calls at day 3, lifetime 2 days (a user `age` Variable and a
    Delete kernel, SL7), capacity 350 via PARCELS_KELP_CAPACITY, W10 forcing, continuity + fixw (WD1, WD5).
  * release times are np.timedelta64 seconds (stock Parcels v4 `ParticleSet(t=...)`); positions are float64 rows of the
    G2.1 release set's "main" subset.
"""
from __future__ import annotations

import atexit
import contextlib
import functools
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np

import p2lib
import parcels
import parcels.kelp.io.interfaces as kio
import parcels.kelp.run.interfaces as ri
from p0lib import REPO

DAY = 86400.0
DT = p2lib.DT                                   # 1200 s
STEPS_PER_DAY = 72                              # = L = floor(86400 / 1200) (SL2)
LOOKAHEAD = 72
CAPACITY_ENV = "PARCELS_KELP_CAPACITY"
SOA_COLS = ("lon", "lat", "z", "t_release", "kelp_status", "failure_reason", "slot_state", "state")   # elem is a hint
SOA_DTYPES = {"particle_id": np.int64, "lon": np.float64, "lat": np.float64, "z": np.float64, "t_release": np.float64,
              "kelp_status": np.int8, "failure_reason": np.int8, "slot_state": np.uint8, "elem": np.int32,
              "state": np.int32}
DRIVER = Path(__file__).resolve().parent / "scripts" / "ck13_driver.py"

_SCRATCH = Path(tempfile.mkdtemp(prefix="runloop_"))
atexit.register(shutil.rmtree, _SCRATCH, ignore_errors=True)


def scratch(name: str) -> Path:
    """A fresh scratch directory (removed at exit of the process)."""
    d = _SCRATCH / name
    d.mkdir(parents=True, exist_ok=True)
    return d


# ------------------------------------------------------------------------------------------------- particle classes
AGE = parcels.Particle.add_variable(parcels.Variable("age", dtype=np.float64, initial=0.0))
CK_CLASS = parcels.Particle.add_variable([parcels.Variable("age", dtype=np.float64, initial=0.0),
                                          parcels.Variable("c32", dtype=np.float32, initial=1.5)])


def td(seconds) -> np.ndarray:
    """Whole seconds -> np.timedelta64[s] array (the release-time type of ParticleSet(t=...))."""
    s = np.asarray(seconds, dtype=np.float64).ravel()
    return np.rint(s).astype(np.int64).astype("timedelta64[s]")


@functools.cache
def _main_rows() -> np.ndarray:
    return p2lib.release_set()[p2lib.subset_masks()["main"]]


def positions(start: int, n: int):
    """(lon, lat, z) float64 copies of rows start..start+n-1 of the G2.1 release set's main subset."""
    r = _main_rows()[start:start + n]
    return r[:, 0].copy(), r[:, 1].copy(), r[:, 2].copy()


@functools.cache
def s3_start():
    """(lon, lat, z, n_transition) of the first S3 case of the F-E fixture (ALIVE -> OUTSIDE, OUT_OF_BOUNDS after step
    n_transition, counted from 1); same selection as kelpstep/test_g23_user_writes.s3_case. n_transition is None if the
    fixture has no such case (the test then fails on its own assertion)."""
    ec = p2lib.edge_cases()
    st, fr = ec["status"], ec["failure_reason"]
    for c in range(len(st)):
        if str(ec["row"][c]) != "S3":
            continue
        for n in range(1, st.shape[1]):
            if st[c, n - 1] == 1 and st[c, n] == 3 and fr[c, n] == 2:
                return float(ec["lon"][c, 0]), float(ec["lat"][c, 0]), float(ec["z"][c, 0]), n
    return None


def make_set(fieldset, lon, lat, z, t_s=None, pclass=None):
    kw = {} if t_s is None else {"t": td(t_s)}
    return parcels.ParticleSet(fieldset, pclass=AGE if pclass is None else pclass, x=np.asarray(lon, np.float64),
                               y=np.asarray(lat, np.float64), z=np.asarray(z, np.float64), **kw)


# ------------------------------------------------------------------------------------------------- environment
@contextlib.contextmanager
def capacity_env(n):
    """PARCELS_KELP_CAPACITY = str(n) for the block (None: removed), restored after."""
    saved = os.environ.get(CAPACITY_ENV)
    try:
        if n is None:
            os.environ.pop(CAPACITY_ENV, None)
        else:
            os.environ[CAPACITY_ENV] = str(n)
        yield
    finally:
        if saved is None:
            os.environ.pop(CAPACITY_ENV, None)
        else:
            os.environ[CAPACITY_ENV] = saved


@contextlib.contextmanager
def run_env(tmp_path, capacity=None):
    """Default run config (mesh_path + continuity + fixw written explicitly, TOML named by PARCELS_KELP_CONFIG; WD1, WD5) and the capacity
    variable for the block."""
    cfg = p2lib.default_config(Path(tmp_path))
    with p2lib.kelp_env(config=cfg), capacity_env(capacity):
        yield cfg


def make_fieldset_variant(keep=None, shift_index=None, shift_s=0):
    """p2lib.make_fieldset (same construction) with a changed time axis, for the "other fieldset times" cases: keep = list of
    record indices to keep (None: all 11); shift_index / shift_s: the time coordinate of that (kept) record moved by shift_s
    seconds (every field alike). Fresh each call (about 6 s, 1 GB)."""
    p2lib.need(p2lib.PERU_MESH, *p2lib.W10.values(), what="derived mesh / W10 forcing")
    import xarray as xr

    def load(kind, var):
        da = xr.open_dataset(p2lib.W10[kind])[var]
        if keep is not None:
            da = da.isel(time_counter=list(keep))
        if shift_index is not None:
            tc = da["time_counter"].values.copy()
            tc[shift_index] = tc[shift_index] + np.timedelta64(int(shift_s), "s")
            da = da.assign_coords(time_counter=("time_counter", tc))
        return da.fillna(0.0)

    coords = xr.open_dataset(p2lib.PERU_MESH)[["glamf", "gphif"]]
    ds = parcels.convert.nemo_to_sgrid(
        fields={"U": load("U", "vozocrtx"), "V": load("V", "vomecrty"), "W": load("W", "vovecrtz")}, coords=coords)
    return parcels.FieldSet.from_sgrid_conventions(ds)


# ------------------------------------------------------------------------------------------------- user kernels
def lifetime_kernel(max_age_s: float, keep_ids=()):
    """SL7 idiom: age += particles.dt, Delete where age >= max_age_s (ids in keep_ids are never deleted)."""
    keep = np.asarray(sorted(keep_ids), dtype=np.int64)

    def Lifetime(particles, fieldset):                      # noqa: N802 (Parcels kernel naming)
        particles.age = particles.age + particles.dt
        old = (particles.age >= max_age_s) & ~np.isin(particles.particle_id, keep)
        particles.state = np.where(old, parcels.StatusCode.Delete, particles.state)

    return Lifetime


class Recorder:
    """A user kernel that records the ids it is called with (one entry per call) and, optionally, runs an action
    action(call_index, particles) first."""

    def __init__(self, action=None):
        self.calls = 0
        self.seen = []
        self.action = action

    def kernel(self):
        rec = self

        def UserRecorder(particles, fieldset):               # noqa: N802
            n = rec.calls
            rec.calls += 1
            rec.seen.append(np.asarray(particles.particle_id).copy())
            if rec.action is not None:
                rec.action(n, particles)

        return UserRecorder


def delete_ids(ids_by_call: dict):
    """A user kernel that deletes the ids in ids_by_call[call_index] at its call_index-th call (0-based)."""
    state = {"n": 0}

    def DeleteIds(particles, fieldset):                      # noqa: N802
        n = state["n"]
        state["n"] += 1
        ids = ids_by_call.get(n)
        if ids:
            particles.state = np.where(np.isin(particles.particle_id, ids), parcels.StatusCode.Delete, particles.state)

    return DeleteIds


NAN_ID, S3_ID, NAN_STEP = 250, 600, 150


def nan_writer(nan_id: int = NAN_ID, step: int = NAN_STEP):
    """v1.30 U2 / v1.35 R31 case: at the step whose start time is `step` * DT the Parcels x of id nan_id is set to NaN.
    Keyed on Parcels' t, so it acts at the same global step in a resumed process."""
    t_hit = float(step) * DT

    def NanWriter(particles, fieldset):                      # noqa: N802
        sel = (np.asarray(particles.particle_id) == nan_id) & (np.asarray(particles.t) == t_hit)
        if sel.any():
            particles.x = np.where(sel, np.nan, particles.x)

    return NanWriter


# ------------------------------------------------------------------------------------------------- execute / observe
def run_steps(pset, kernels, steps: int, dt: float = DT, output_file=None):
    pset.execute(kernels, dt=dt, runtime=float(steps) * abs(dt), output_file=output_file, verbose_progress=False)


def observe(pset) -> dict:
    """Everything the SL/CK tests read between execute calls: SoA copies, array objects, data pointers, lengths, the clock,
    the queue and the number of particles of Parcels' data."""
    soa = ri.kelp_state(pset)
    clock = kio.kelp_run_clock(pset)
    q = kio.kelp_release_queue(pset)
    arrs = {f: getattr(soa, f) for f in p2lib.SOA_FIELDS}
    return {"clock": clock, "queue": q, "snap": p2lib.snap(soa), "arrs": arrs,
            "ptr": {f: a.__array_interface__["data"][0] for f, a in arrs.items()},
            "length": {f: len(a) for f, a in arrs.items()}, "capacity": soa.capacity, "n_data": len(pset)}


def bits(a) -> bytes:
    """Bytes of an array with its dtype and shape (bit identity, NaN payloads included)."""
    a = np.ascontiguousarray(a)
    return repr((a.dtype.str, a.shape)).encode() + a.tobytes()


def same_array(a, b) -> bool:
    return bits(a) == bits(b)


def id_to_slot(snap) -> dict:
    ids = snap["particle_id"]
    return {int(i): int(p) for p, i in enumerate(ids) if i >= 0}


# ------------------------------------------------------------------------------------------------- checkpoint test set
class CkKernel:
    """User kernel of the checkpoint tests: age += dt (float64), c32 += 0.25 (float32), id 3 deleted at its call index 1."""

    def __init__(self):
        self.n = 0

    def kernel(self):
        me = self

        def UserCk(particles, fieldset):                      # noqa: N802
            n = me.n
            me.n += 1
            particles.age = particles.age + particles.dt
            particles.c32 = particles.c32 + np.float32(0.25)
            if n == 1:
                particles.state = np.where(np.asarray(particles.particle_id) == 3, parcels.StatusCode.Delete,
                                           particles.state)

        return UserCk


def ck_positions():
    lon, lat, z = positions(0, 20)
    t = np.array([0.0] * 12 + [6 * DAY] * 8)
    return lon, lat, z, t


def ck_fresh_set(fieldset=None, pclass=None):
    """20 particles of CK_CLASS: ids 0..11 at t = 0, ids 12..19 queued for day 6."""
    lon, lat, z, t = ck_positions()
    return make_set(p2lib.shared_fieldset() if fieldset is None else fieldset, lon, lat, z, t,
                    CK_CLASS if pclass is None else pclass)


@functools.cache
def ck_pset(steps: int = 360):
    """The set of the checkpoint-file tests after `steps` steps (default 5 days) at capacity 30: ids 0..11 live, id 3 RETIRED,
    18 FREE slots, ids 12..19 in the release queue (not due: release_step 432 > steps + L). Cached; tests only read it and call
    write_checkpoint on it."""
    pset = ck_fresh_set()
    with tempfile.TemporaryDirectory() as tmp, run_env(tmp, 30):
        run_steps(pset, [ri.AdvectionRK4_3D_KELP, CkKernel().kernel()], steps)
    return pset


def ck_kernels():
    return [ri.AdvectionRK4_3D_KELP, CkKernel().kernel()]


def npz_members(path) -> dict:
    with np.load(str(path), allow_pickle=False) as z:
        return {k: z[k] for k in z.files}


def rewrite_npz(src, dst, meta_edit=None, drop=(), replace=None) -> None:
    """Copy of a checkpoint file with edits: meta_edit(dict) -> dict applied to the decoded JSON, members in `drop` removed,
    `replace` {name: array} substituted. Uses numpy.savez (the contract's writer), so the file is a valid .npz."""
    m = npz_members(src)
    if meta_edit is not None:
        meta = json.loads(str(m["meta"]))
        m["meta"] = np.array(json.dumps(meta_edit(meta)))
    for k in drop:
        m.pop(k)
    for k, v in (replace or {}).items():
        m[k] = v
    np.savez(str(dst), **m)


# ------------------------------------------------------------------------------------------------- the SL8 scenario
def sl8_build(fieldset, extras: bool = False, pclass=None):
    """-> (base set, added set). base: 100 particles per day at days 0..5 (ids 0..599); with extras also the F-E S3 particle
    as id 600 released at t = 0 (it leaves the domain: an OUTSIDE particle). added: 50 particles released at day 4 (ids
    0..49 until `add` offsets them)."""
    lon, lat, z = positions(0, 650)
    t = np.repeat(np.arange(6) * DAY, 100)
    bl, ba, bz, bt = lon[:600], lat[:600], z[:600], t
    if extras:
        sl, sa, sz, _ = s3_start()
        bl, ba, bz, bt = np.append(bl, sl), np.append(ba, sa), np.append(bz, sz), np.append(bt, 0.0)
    base = make_set(fieldset, bl, ba, bz, bt, pclass)
    added = make_set(fieldset, lon[600:], lat[600:], z[600:], np.full(50, 4 * DAY), pclass)
    return base, added


@functools.cache
def sl8_stepwise(capacity: int) -> dict:
    """The SL8 scenario with one execute call per step (432 steps), observed between every two calls (step boundaries).
    -> {"obs": [observation after step n, n = 0..431], "before_add": observation after step 215, "after_add": observation
    right after `add` at day 3, "pset_ids_after_add": ids of Parcels' data}."""
    fs = p2lib.shared_fieldset()
    base, added = sl8_build(fs)
    kernels = [ri.AdvectionRK4_3D_KELP, lifetime_kernel(2 * DAY)]
    out = {"obs": []}
    with tempfile.TemporaryDirectory() as tmp, run_env(tmp, capacity):
        for n in range(6 * STEPS_PER_DAY):
            if n == 3 * STEPS_PER_DAY:
                out["before_add"] = out["obs"][-1]
                base.add(added)
                out["after_add"] = observe(base)
                out["pset_ids_after_add"] = np.asarray(base.particle_id).copy()
            run_steps(base, kernels, 1)
            out["obs"].append(observe(base))
    return out


COLS_HOOK = SOA_COLS


class StepHook:
    """A user kernel (last in the list) recording, at every step, the live slots' SoA columns by particle_id and the
    Parcels-visible values it is called with; observation is mid-step (after the KELP step, K5 (6))."""

    def __init__(self):
        self.pset = None
        self.records = []

    def kernel(self):
        h = self

        def StepHookKernel(particles, fieldset):                # noqa: N802
            soa = ri.kelp_state(h.pset)
            live = soa.particle_id >= 0
            ids = soa.particle_id[live]
            o = np.argsort(ids)
            cols = {f: getattr(soa, f)[live][o].copy() for f in COLS_HOOK}
            pid = np.asarray(particles.particle_id)
            o2 = np.argsort(pid)
            vis = {k: np.asarray(getattr(particles, k))[o2].copy()
                   for k in ("particle_id", "x", "y", "z", "t", "state", "age")}
            h.records.append({"ids": ids[o].copy(), "cols": cols, "vis": vis})

        return StepHookKernel


@functools.cache
def sl8_daily(capacity: int) -> dict:
    """The SL8 scenario in 6 daily execute calls with a ParticleFile per call (outputdt 21600 s) and a StepHook; the add at
    day 3. -> {"hook": per-step records, "files": [6 paths], "boundary": [observation after each call]}."""
    fs = p2lib.shared_fieldset()
    base, added = sl8_build(fs)
    hook = StepHook()
    hook.pset = base
    kernels = [ri.AdvectionRK4_3D_KELP, lifetime_kernel(2 * DAY), hook.kernel()]
    outdir = scratch(f"sl8_daily_cap{capacity}")
    files, boundary = [], []
    with tempfile.TemporaryDirectory() as tmp, run_env(tmp, capacity):
        for day in range(6):
            if day == 3:
                base.add(added)
            pf = parcels.ParticleFile(outdir / f"day{day}.parquet", outputdt=21600.0, mode="w")
            run_steps(base, kernels, STEPS_PER_DAY, output_file=pf)
            files.append(pf.path)
            boundary.append(observe(base))
    return {"hook": hook.records, "files": files, "boundary": boundary}


# ------------------------------------------------------------------------------------------------- output files
def read_groups(path):
    """-> (schema [(name, str(arrow type))], row groups [{column: numpy array}]) of a Parquet output file."""
    import pyarrow.parquet as pq
    pf = pq.ParquetFile(str(path))
    schema = [(f.name, str(f.type)) for f in pf.schema_arrow]
    groups = []
    for i in range(pf.num_row_groups):
        t = pf.read_row_group(i)
        groups.append({n: np.asarray(t.column(n).to_numpy(zero_copy_only=False)) for n in t.column_names})
    return schema, groups


def groups_equal(a: dict, b: dict) -> str | None:
    """None if two row groups are equal bit for bit (columns, order, dtypes, values), else a reason."""
    if list(a) != list(b):
        return f"columns {list(a)} != {list(b)}"
    for k in a:
        if not same_array(a[k], b[k]):
            return f"column {k} differs"
    return None


# ------------------------------------------------------------------------------------------------- state dumps (G3.3)
def state_dump(pset) -> dict:
    """Arrays of everything CK13 (1)-(3) compares, from the public accessors and pset._data / _pos64 (named by CK6)."""
    soa = ri.kelp_state(pset)
    clock = kio.kelp_run_clock(pset)
    q = kio.kelp_release_queue(pset)
    d = {}
    for f in p2lib.SOA_FIELDS:
        d[f"soa__{f}"] = np.array(getattr(soa, f))
    for k, v in pset._data.items():
        d[f"pdata__{k}"] = np.array(v)
    for k, v in pset._pos64.items():
        d[f"pos64__{k}"] = np.array(v)
    for f in ("particle_id", "lon", "lat", "z", "t_release"):
        d[f"queue__{f}"] = np.array(getattr(q, f))
    d["clock_f8"] = np.array([clock.t_run_start, clock.dt, clock.t], dtype=np.float64)
    d["clock_i8"] = np.array([clock.step_next, clock.next_id, clock.capacity, clock.lookahead_steps], dtype=np.int64)
    d["pdata_order"] = np.array(json.dumps(list(pset._data)))
    try:
        builds = {str(k): int(v) for k, v in kio.kelp_record_builds(pset).items()}
    except ValueError:
        builds = None
    d["builds"] = np.array(json.dumps(builds))
    return d


def save_dump(pset, path) -> None:
    np.savez(str(path), **state_dump(pset))


def load_dump(path) -> dict:
    with np.load(str(path), allow_pickle=False) as z:
        d = {k: z[k] for k in z.files}
    d["builds"] = json.loads(str(d["builds"]))
    d["pdata_order"] = json.loads(str(d["pdata_order"]))
    return d


def dump_differences(a: dict, b: dict) -> list[str]:
    """Names of the members that differ between two dumps (bit for bit); [] if equal."""
    bad = []
    keys = sorted(set(a) | set(b))
    for k in keys:
        if k in ("builds",):
            continue
        if k not in a or k not in b:
            bad.append(f"{k}: missing on one side")
        elif k == "pdata_order":
            if a[k] != b[k]:
                bad.append(k)
        elif not same_array(a[k], b[k]):
            bad.append(k)
    return bad


# ------------------------------------------------------------------------------------------------- driver subprocess
def run_driver(args: list, timeout: float = 5400.0) -> subprocess.CompletedProcess:
    """scripts/ck13_driver.py through orchestra/bin/run (never check.py, MP3); PARCELS_KELP_* removed from its environment
    (the driver sets its own)."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("PARCELS_KELP_")}
    return subprocess.run([str(REPO / "orchestra" / "bin" / "run"), "python", str(DRIVER), *[str(a) for a in args]],
                          cwd=str(REPO), env=env, capture_output=True, text=True, timeout=timeout)


def driver_tail(p: subprocess.CompletedProcess) -> str:
    return f"rc={p.returncode}\n{p.stdout[-1500:]}\n{p.stderr[-2500:]}"
