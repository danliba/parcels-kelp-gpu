"""Helpers of the stream suite, part 1 (G5.1 files, P5a G4.2b / G4.3a / G4.4a files; P5-T4a; MERGE_SPEC v1.69 FW1-FW6, v1.70 RW1-RW4, v1.75 GB6, v1.77 AC1 / AC3 /
AC7, v1.78 fixtures). P5-T4b adds its own helpers in other files.

RULES OF THIS MODULE (tests/contract/conftest.py classify_failure, MERGE_SPEC v1.37 E5), as tests/contract/gpu/_gpulib.py:
  * no assert / pytest.fail here: an exception raised outside a tests/contract/**/test_*.py file is classified "other" (a test defect) unless its innermost
    repository frame is under src/parcels/. Helpers return data or lists of problems; the test files assert. The exception is p2lib.need (a missing
    fixture file is a failure, never a skip).
  * the interfaces are imported with plain imports (v1.27 binding rules), never importorskip; nothing here imports an implementation module.
  * fixtures are READ (F-W2 ~/data/golden/p5x/cpu_wrap_fixw, F-G2 ~/data/golden/p5x/gpu_ref_fixw, F-R ~/data/golden/p4/kelp_rng, F-C2 ~/data/golden/p5x/cpu_ref_fixw); tests never
    regenerate them. No CPU build is run (v1.58 CR7).
  * tolerances come from orchestra/contracts/tolerances.yaml (P5.G5.1.*, P5a.G4.*); no number of the contract is typed here.
Reused by import (never edited): tests/contract/gpu/_gpulib.py (G) and _g42lib.py (L), tests/contract/p0lib.py, p2lib.py.
"""
from __future__ import annotations

import ast
import atexit
import contextlib
import functools
import gc
import json
import os
import shutil
import subprocess
import tempfile
from collections import Counter
from pathlib import Path

import numpy as np

import _g42lib as L
import _gpulib as G
import p0lib
import p2lib
from p0lib import GOLDEN_ROOT, REPO

DAY = 86400.0
DT = G.DT
SEG = G.SEGMENT_S                                   # 14400 s: the output interval of the F-W runs
N = p2lib.N_PART
FW_DIR = GOLDEN_ROOT / "p5x" / "cpu_wrap_fixw"                        # F-W2 (TF12, TF42): continuity + fixw
FG_DIR = GOLDEN_ROOT / "p5x" / "gpu_ref_fixw"                         # F-G2 (TF14, TF40, TF41): continuity + fixw
M31 = p0lib.forcing_paths("m31")
M31_NREC = p0lib.M31_NREC

#: the two F-W runs: (directory of F-W, on_exhausted, t_start s, dt s, runtime s). The inputs come from the contract (v1.70 RW1 / RW3) and F-W's
#: records_order.json repeats them (checked by test_g51_ring_loads: the run parameters equal the fixture's).
CASES = {
    "cycle": dict(dir="cycle_day28_to_34", on_exhausted="cycle", t0=28 * DAY, dt=DT, runtime=6 * DAY),
    "backward": dict(dir="backward_day12_to_8", on_exhausted="stop", t0=12 * DAY, dt=-DT, runtime=4 * DAY),
}

_SCRATCH = Path(tempfile.mkdtemp(prefix="stream_suite_"))
atexit.register(shutil.rmtree, _SCRATCH, ignore_errors=True)


def scratch(prefix: str) -> Path:
    return Path(tempfile.mkdtemp(prefix=prefix, dir=str(_SCRATCH)))


# ------------------------------------------------------------------------------------------------------------- tolerances
def tol(phase: str, gate: str, entry: str) -> dict:
    """tolerances.yaml <phase>.<gate>.<entry> (a dict with abs, rel, thresholds, metric, ...)."""
    return G._tolerances()[phase][gate][entry]


def exact_entry_problems(entry: dict) -> list[str]:
    """An exact entry (abs 0, rel 0, exact_expected true): problems if the file says otherwise (the test then compares exactly, never with a number of its own)."""
    out = []
    if entry.get("abs") != 0 or entry.get("rel") != 0:
        out.append(f"abs/rel are {entry.get('abs')!r}/{entry.get('rel')!r}, not 0/0")
    if entry.get("exact_expected") is not True:
        out.append(f"exact_expected is {entry.get('exact_expected')!r}")
    return out


# ------------------------------------------------------------------------------------------------------------- caches
class _Raised:
    def __init__(self, exc):
        self.exc = exc


def cached(fn):
    """functools.cache that also remembers an exception (a failing 30 s run is not repeated by every test that asks for it); the exception is re-raised."""
    store: dict = {}

    @functools.wraps(fn)
    def wrapper(*a):
        if a not in store:
            try:
                store[a] = fn(*a)
            except BaseException as e:                  # noqa: BLE001  (KeyboardInterrupt included: stored only to be re-raised)
                store[a] = _Raised(e)
        r = store[a]
        if isinstance(r, _Raised):
            raise r.exc
        return r

    wrapper.cache_clear = store.clear
    HOST_CACHES.append(wrapper)
    return wrapper


HOST_CACHES: list = []


def drop_host_caches() -> None:
    """Forget every host object this module caches (the M31 fieldset is about 3 GB) before a child process starts or a context is closed."""
    for f in HOST_CACHES:
        f.cache_clear()
    m31_fieldset.cache_clear()
    gc.collect()


def release_parent_context() -> None:
    """CX5 / GS2: drop the cached fieldset and the device objects and close this process's context (the next use creates a fresh one). The cached RESULTS of runs
    (small host arrays) stay."""
    m31_fieldset.cache_clear()
    G.release_parent_context()


# ------------------------------------------------------------------------------------------------------------- fixtures
def fw(case: str) -> dict:
    """F-W of one case: {"order": records_order.json (dict), "final": final_state.npz (dict of arrays by ascending particle_id), "rows": traj.parquet rows}."""
    return _fw(case)


@cached
def _fw(case: str) -> dict:
    d = FW_DIR / CASES[case]["dir"]
    p2lib.need(d / "records_order.json", d / "final_state.npz", d / "traj.parquet", what=f"F-W2 cpu_wrap_fixw/{CASES[case]['dir']}")
    with np.load(d / "final_state.npz", allow_pickle=False) as z:
        final = {k: z[k] for k in z.files}
    return {"order": json.loads((d / "records_order.json").read_text()), "final": final, "rows": G.read_rows(d / "traj.parquet")}


@cached
def fg_provenance() -> dict:
    p2lib.need(FG_DIR / "PROVENANCE.json", what="F-G2 gpu_ref_fixw/PROVENANCE.json")
    return json.loads((FG_DIR / "PROVENANCE.json").read_text())


@cached
def fg_npz(rel: str) -> dict:
    p2lib.need(FG_DIR / rel, what=f"F-G2 gpu_ref_fixw/{rel}")
    with np.load(FG_DIR / rel, allow_pickle=False) as z:
        return {k: z[k] for k in z.files}


@cached
def fg_rng(name: str) -> np.ndarray:
    p2lib.need(FG_DIR / "rng" / f"{name}.npy", what=f"F-G2 gpu_ref_fixw/rng/{name}.npy")
    a = np.load(FG_DIR / "rng" / f"{name}.npy", allow_pickle=False)
    a.setflags(write=False)
    return a


# ------------------------------------------------------------------------------------------------------------- M31 inputs
@functools.cache
def m31_fieldset():
    """The fieldset oracle/p5_cpu_wrap.py builds (nemo_to_sgrid of the M31 files with glamf / gphif coords, U / V / W with fillna(0.0)); about 3 GB, shared by the runs
    (never mutated)."""
    p2lib.need(p2lib.PERU_MESH, *M31.values(), what="derived mesh / M31 forcing")
    import parcels
    import xarray as xr

    def load(kind, var):
        return xr.open_dataset(M31[kind])[var].fillna(0.0)

    coords = xr.open_dataset(p2lib.PERU_MESH)[["glamf", "gphif"]]
    ds = parcels.convert.nemo_to_sgrid(fields={"U": load("U", "vozocrtx"), "V": load("V", "vomecrty"), "W": load("W", "vovecrtz")}, coords=coords)
    return parcels.FieldSet.from_sgrid_conventions(ds)


def m31_file_times() -> np.ndarray:
    """Record times of the M31 files, s from record 0 (31 daily records, v1.69 FW1 / FW3)."""
    return np.arange(M31_NREC) * DAY


def bracket(t: float, direction: int, on_exhausted: str):
    import parcels.kelp.run.interfaces as ri
    return ri.resolve_time_bracket(float(t), m31_file_times(), on_exhausted, direction)


def next_record_after(t_start: float, dt: float, n_steps: int, on_exhausted: str):
    """RT3's record after a run's last bracket (the lookahead): the record that enters the bracket at the next bracket change, found with the CPU's
    resolve_time_bracket for the step times t_last + n * dt (as tests/contract/gpu/_gpulib.next_record_after, on the M31 file times)."""
    d = 1 if dt > 0 else -1
    t_last = t_start + (n_steps - 1) * dt
    cur = set(_recs(bracket(t_last, d, on_exhausted)))
    for n in range(1, 4 * M31_NREC * G.STEPS_PER_DAY):
        br = bracket(t_last + n * dt, d, on_exhausted)
        if br is None:
            return None
        if set(_recs(br)) != cur:
            new = set(_recs(br)) - cur
            return sorted(new)[0] if new else None
    return None


def _recs(br) -> tuple[int, int]:
    return int(br.idx_a), int(br.idx_b)


# ------------------------------------------------------------------------------------------------------------- the loads comparison (RW1)
def loads_problems(loads, ref_order, lookahead, builds=None, missing=0) -> list[str]:
    """RW1 / FW5: `loads` equals the reference order read from F-W, optionally followed by exactly RT3's one next record (`lookahead`); missing == 0;
    Counter(loads) == kelp_record_builds (RT8); a record is loaded again only after it left the ring (in these runs no record is needed twice, so no
    record may be loaded twice)."""
    loads, ref = [int(x) for x in loads], [int(x) for x in ref_order]
    out = []
    if loads[:len(ref)] != ref:
        out.append(f"loads {loads} do not start with F-W's order {ref}")
    extra = loads[len(ref):]
    if len(extra) > 1:
        out.append(f"{len(extra)} extra loads after F-W's order: {extra} (at most one, RT3's lookahead)")
    elif len(extra) == 1 and lookahead is not None and extra[0] != lookahead:
        out.append(f"the extra load {extra[0]} is not RT3's next record {lookahead}")
    elif len(extra) == 1 and lookahead is None:
        out.append(f"an extra load {extra[0]} although no next record exists")
    dup = sorted(k for k, c in Counter(loads).items() if c > 1)
    if dup:
        out.append(f"records loaded more than once: {dup}")
    if int(missing) != 0:
        out.append(f"missing == {missing}")
    if builds is not None and Counter(loads) != Counter({int(k): int(v) for k, v in builds.items()}):
        out.append(f"Counter(loads) {dict(Counter(loads))} != kelp_record_builds {dict(builds)} (RT8)")
    return out


# ------------------------------------------------------------------------------------------------------------- the GPU runs on M31 (F-W's runs)
@cached
def m31_run(case: str, depth: int) -> dict:
    """The p0 golden 10k release set released at F-W's start time and run on the GPU build exactly as oracle/p5_cpu_wrap.py runs the CPU build (M31, default config: continuity + fixw,
    outputs every 14,400 s to a Parquet file), at ring depth `depth` (3: the plan monkeypatched as RR4, tests/contract/gpu/_g42lib.ring_depth_three). Host data only:
    {"device", "loads", "builds", "missing", "plan_depth", "final" (kelp_state by particle_id), "rows" (Parquet), "steps", "t_end", "run_s"}."""
    import time
    import parcels
    import parcels.gpu.device.interfaces as di
    import parcels.kelp.io.interfaces as kio
    import parcels.kelp.run.interfaces as ri
    c = CASES[case]
    rel = p2lib.release_set()
    fs = m31_fieldset()
    tmp = scratch(f"m31_{case}_d{depth}_")
    pq = tmp / "traj.parquet"
    pset = parcels.ParticleSet(fieldset=fs, x=rel[:, 0].copy(), y=rel[:, 1].copy(), z=rel[:, 2].copy(),
                               t=np.full(N, c["t0"]).astype(np.int64).astype("timedelta64[s]"))
    out: dict = {}
    try:
        with G.gpu_run_env(tmp, on_exhausted=c["on_exhausted"]):
            out["device"] = G.device_name_of_run()
            t0 = time.perf_counter()
            with (L.ring_depth_three() if depth == 3 else contextlib.nullcontext()):
                pf = parcels.ParticleFile(pq, outputdt=SEG, mode="w")
                pset.execute([ri.AdvectionRK4_3D_KELP], dt=c["dt"], runtime=c["runtime"], output_file=pf, verbose_progress=False)
            out["run_s"] = time.perf_counter() - t0
            stats = di.kelp_prefetch_stats(pset)
            clock = kio.kelp_run_clock(pset)
            out.update(loads=tuple(int(x) for x in stats.loads), missing=int(stats.missing), plan_depth=int(di.kelp_device_plan(pset).ring_depth),
                       builds={int(k): int(v) for k, v in kio.kelp_record_builds(pset).items()}, final=G.state_by_id(pset),
                       steps=int(clock.step_next), t_end=float(clock.t))
        out["rows"] = G.read_rows(pq)
    finally:
        del pset
        gc.collect()
        G.release_parent_context()
    return out


# ------------------------------------------------------------------------------------------------------------- Parquet rows by id and time
def rows_by_time(rows: dict, n_ids: int, times) -> dict:
    """Parquet rows -> {"x", "y", "z" (float64 of the stored float32), "status", "reason", "present"} arrays (n_times, n_ids) by particle_id and time (matched by
    time VALUE, CR2 / T6); a missing row leaves present False. Time values that are not in `times` are counted in "n_unmatched"."""
    times = np.asarray(times, np.float64)
    k = {float(t): i for i, t in enumerate(times)}
    out = {n: np.full((len(times), n_ids), np.nan) for n in ("x", "y", "z")}
    out["status"] = np.full((len(times), n_ids), -1, np.int16)
    out["reason"] = np.full((len(times), n_ids), -1, np.int16)
    out["present"] = np.zeros((len(times), n_ids), bool)
    tix = np.array([k.get(float(t), -1) for t in rows["t"]], np.int64)
    pid = np.asarray(rows["particle_id"], np.int64)
    ok = (tix >= 0) & (pid >= 0) & (pid < n_ids)
    ti, pi = tix[ok], pid[ok]
    for src, dst in (("x", "x"), ("y", "y"), ("z", "z")):
        out[dst][ti, pi] = np.asarray(rows[src], np.float64)[ok]
    out["status"][ti, pi] = np.asarray(rows["kelp_status"])[ok]
    out["reason"][ti, pi] = np.asarray(rows["failure_reason"])[ok]
    out["present"][ti, pi] = True
    out["n_unmatched"] = int((~ok).sum())
    out["n_rows"] = int(len(pid))
    return out


def code_problems(a: dict, b: dict, times) -> list[str]:
    """Codes (kelp_status, failure_reason) of two rows_by_time results: exact at every time for every id; missing rows are problems; names the first ids."""
    out = []
    for name, d in (("result", a), ("reference", b)):
        if d["n_unmatched"] or not d["present"].all():
            out.append(f"{name}: {int((~d['present']).sum())} missing rows, {d['n_unmatched']} rows at other times than the reference's")
    bad = (a["status"] != b["status"]) | (a["reason"] != b["reason"])
    for ti in np.nonzero(bad.any(axis=1))[0][:5]:
        ids = np.nonzero(bad[ti])[0]
        out.append(f"t = {float(times[ti])} s: codes differ for {len(ids)} ids, e.g. particle_id {ids[:5].tolist()}")
    return out


def identical_rows_problems(a: dict, b: dict, times) -> list[str]:
    """RW4: lon, lat, z (the stored values) and codes bit for bit at every output time per particle_id."""
    out = code_problems(a, b, times)
    for n in ("x", "y", "z"):
        d = G.differing(a[n], b[n])
        for ti in np.nonzero(d.any(axis=1))[0][:5]:
            ids = np.nonzero(d[ti])[0]
            out.append(f"{n} at t = {float(times[ti])} s: {len(ids)} ids differ, e.g. particle_id {ids[:5].tolist()}")
    return out


def final_state_problems(a: dict, b: dict, cols=("lon", "lat", "z", "kelp_status", "failure_reason", "state")) -> list[str]:
    """Float64 kelp_state by ascending particle_id: ids equal and every column bit for bit; names the first ids."""
    out = [] if np.array_equal(a["particle_id"], b["particle_id"]) else ["particle_ids differ"]
    if out:
        return out
    for c in cols:
        d = G.differing(a[c], b[c]) if np.asarray(a[c]).dtype == np.float64 else (np.asarray(a[c]) != np.asarray(b[c]))
        if d.any():
            out.append(f"{c}: {int(d.sum())} ids differ, e.g. particle_id {np.asarray(a['particle_id'])[np.nonzero(d)[0][:5]].tolist()}")
    return out


def plant_ulp(arr_by_time: np.ndarray, ti: int, pid: int) -> np.ndarray:
    """A copy with one value moved by one ulp (the test of the test)."""
    c = np.array(arr_by_time)
    c[ti, pid] = np.nextafter(c[ti, pid], np.inf)
    return c


# ------------------------------------------------------------------------------------------------------------- RW2: step_scalars vs FK4's expressions
STAGE_C = (0, 0.5, 0.5, 1)


def fbits(x) -> int:
    return int(np.float64(x).view(np.uint64))


def expected_scalars(br, payload, dt, time_dir):
    """FK4's host scalars as plain Python float expressions (written out from MERGE_SPEC v1.48 FK4, as tests/contract/gpu/test_g43_time_blend.expected): the alpha,
    the outer mode with its 1e-12 snaps, the payload's next record and dt_to_next, the stage weights c * dt / dt_to_next for c in (0, 0.5, 0.5, 1), their complements
    and stage modes. None if the CPU would refuse (non-positive dt_to_next or dt above it)."""
    steady = payload.idx_vel_next == -1
    if not steady and (payload.dt_to_next <= 0.0 or dt > payload.dt_to_next + 1e-9):
        return None
    alpha = 0.0 if br.t_b <= br.t_a else (br.t_wrapped - br.t_a) / (br.t_b - br.t_a)
    if br.idx_a == br.idx_b or abs(alpha) < 1e-12:
        outer = 0
    elif abs(alpha - 1.0) < 1e-12:
        outer = 1
    else:
        outer = 2
    sa, sb, sm = [], [], []
    for c in STAGE_C:
        a_c = 0.0 if steady else c * dt / payload.dt_to_next
        sa.append(a_c)
        sb.append(1.0 - a_c)
        sm.append(0 if (steady or a_c < 1e-12) else (1 if a_c > 1.0 - 1e-12 else 2))
    return {"idx_a": br.idx_a, "idx_b": br.idx_b, "alpha": alpha, "beta": 1.0 - alpha, "outer_mode": outer, "next_record": payload.idx_vel_next,
            "dt_to_next": 0.0 if steady else payload.dt_to_next, "stage_alpha": tuple(sa), "stage_beta": tuple(sb), "stage_mode": tuple(sm), "dt": dt,
            "time_dir": time_dir}


def scalars_problems(sc, exp, label) -> list[str]:
    """Field by field: floats by bit pattern, modes and indices by value."""
    bad = []
    for k, v in exp.items():
        got = getattr(sc, k)
        if isinstance(v, tuple):
            ok = len(got) == len(v) and all((fbits(a) == fbits(b)) if isinstance(b, float) else a == b for a, b in zip(got, v))
        elif isinstance(v, float):
            ok = isinstance(got, float) and fbits(got) == fbits(v)
        else:
            ok = got == v and int(got) == int(v)
        if not ok:
            bad.append(f"{label}: {k}: got {got!r}, expected {v!r}")
    return bad


def fw3_bracket(t: float):
    """FW3's rule written out from the contract text: P = 2,678,400 s; t' = t mod P; t' in [k * 86400, (k + 1) * 86400), k = 0..29 -> (k, k + 1);
    t' in [2,592,000, 2,678,400) -> (30, 0)."""
    p = 2_592_000.0 + DAY
    tp = t % p
    k = int(tp // DAY)
    return (30, 0) if k == 30 else (k, k + 1)


# ------------------------------------------------------------------------------------------------------------- RW2 (2): records 30 and 0 of M31 on the device
@functools.lru_cache(maxsize=4)
def cpu_record_m31(record: int):
    """RecordVelocity of one M31 record from the Phase 1 functions (an input builder, CR7; as tests/contract/p2lib.record_velocity_fixw on the W10 files):
    face_velocities, face_fluxes, w_from_continuity, w_at_seam(CONTINUITY, FIXW) (CL4 (a), WD1: a step input, so the default pair), and the float32 u, v the
    loader takes."""
    p2lib.need(*M31.values(), what="derived M31 forcing")
    import parcels.gpu.step.interfaces as si
    from parcels.gpu import interfaces as gi
    from parcels.kelp import interfaces as ki
    m = p2lib.get_mesh()
    u, v = ki.face_velocities(M31["U"], M31["V"], record, m)
    fu, fv = ki.face_fluxes(u, v, m)
    wc = gi.w_from_continuity(fu, fv, m.area, m.nlev)
    d, H = p2lib.seam_dh()
    w = gi.w_at_seam(wc, None, gi.WSource.CONTINUITY, gi.WSurface.FIXW, d, H, m.nlev)
    return si.RecordVelocity(record, u, v, w)


@G.register_device_cache
@functools.cache
def m31_slots(*records: int):
    """One ring slot per record of M31 loaded through the GPU `load_record` (the run path's loader, RT5) from the CPU record's narrowed u, v (exact: they are widened
    float32 values), CONTINUITY / FIXW. Returns the slots in the order of `records`; the staging arrays are kept alive with them."""
    import parcels.gpu.cuda.interfaces as ci
    cuda = G.cuda_module()
    gmesh = G.gpu_step_mesh()
    slots, keep = [], []
    stream = cuda.stream()
    for r in records:
        rv = cpu_record_m31(r)
        u32, v32 = rv.u.astype(np.float32), rv.v.astype(np.float32)
        s, w_staging = ci.allocate_record_slots(1, u32.shape[0], u32.shape[1], u32.shape[2], file_w=False)
        ci.load_record(s[0], r, u32, v32, gmesh, G.wsource("CONTINUITY"), G.wsurface("FIXW"), stream, w_file_up=None, w_staging=w_staging)
        slots.append(s[0])
        keep.append(w_staging)
    stream.synchronize()
    return tuple(slots), tuple(keep)


# ------------------------------------------------------------------------------------------------------------- child processes (GS2)
def run_child(script: Path, args, timeout=5400) -> dict:
    """`script` through orchestra/bin/run in a fresh interpreter (environment of the suite without PARCELS_KELP_*, PARCELS_KELP_DEVICE = cuda); the parent's context is
    closed first (CX5 / GS2). Never started by check.py (MP3). Returns {"rc", "tail", "stdout", "stderr"}."""
    release_parent_context()
    env = {k: v for k, v in os.environ.items() if not k.startswith("PARCELS_KELP_")}
    env["PARCELS_KELP_DEVICE"] = "cuda"
    cmd = [str(REPO / "orchestra" / "bin" / "run"), "python", str(script), *[str(a) for a in args]]
    p = subprocess.run(cmd, cwd=str(REPO), env=env, capture_output=True, text=True, timeout=timeout)
    return {"rc": p.returncode, "stdout": p.stdout, "stderr": p.stderr, "tail": f"rc={p.returncode}\n{p.stdout[-1500:]}\n{p.stderr[-2500:]}"}


# ------------------------------------------------------------------------------------------------------------- G4.3a: dispatcher options (AC1, MM1)
def production_dispatcher(info):
    """FK11 (2) / the KernelInfo docstring: `py_func` itself if it is a dispatcher, else the attribute `name` of the Python function's module."""
    import importlib
    f = info.py_func
    if hasattr(f, "targetoptions"):
        return f
    mod = importlib.import_module(getattr(f, "__module__", "parcels.gpu.cuda._step"))
    d = getattr(mod, info.name, None)
    return d if hasattr(d, "targetoptions") else None


def option_findings(kernels) -> list[str]:
    """AC1 / MM1: "<name>: <what>" for every kernel without a production dispatcher or whose dispatcher's targetoptions["fastmath"] is not the object False."""
    out = []
    for k in kernels:
        d = production_dispatcher(k)
        if d is None:
            out.append(f"{k.name}: no production dispatcher found")
        elif "fastmath" not in d.targetoptions:
            out.append(f"{k.name}: targetoptions has no 'fastmath' key")
        elif d.targetoptions["fastmath"] is not False:
            out.append(f"{k.name}: targetoptions['fastmath'] is {d.targetoptions['fastmath']!r}")
    return out


@contextlib.contextmanager
def observe_compile_options():
    """Log the `fastmath` keyword of every call of `numba.cuda.jit` and `numba.cuda.compile_ptx` made inside the block (the two ways a scan twin is compiled), by
    wrapping both on `numba.cuda` and on every attribute of a loaded parcels.gpu.cuda module that IS the original function (a `from numba.cuda import compile_ptx`).
    Yields the list of (function name, fastmath value or the string "<absent>", device flag) entries. The calls go through to the originals. Which function a twin builder uses is
    not in the contract: a block that logs nothing means the twin cannot be observed this way."""
    import sys
    from numba import cuda
    calls: list = []
    saved: list = []

    def wrap(name, orig):
        def wrapper(*a, **k):
            calls.append((name, k.get("fastmath", "<absent>"), bool(k.get("device", False))))
            return orig(*a, **k)
        return wrapper

    try:
        for name in ("jit", "compile_ptx"):
            orig = getattr(cuda, name)
            w = wrap(name, orig)
            saved.append((cuda, name, orig))
            setattr(cuda, name, w)
            for mn, m in list(sys.modules.items()):
                if mn.startswith("parcels.gpu.cuda") and m is not None:
                    for an, av in list(vars(m).items()):
                        if av is orig:
                            saved.append((m, an, orig))
                            setattr(m, an, w)
        yield calls
    finally:
        for obj, attr, orig in saved:
            setattr(obj, attr, orig)


@contextlib.contextmanager
def dispatcher_fastmath(dispatcher, value):
    """`dispatcher.targetoptions["fastmath"]` set to `value` for the block and restored after."""
    old = dispatcher.targetoptions.get("fastmath", KeyError)
    dispatcher.targetoptions["fastmath"] = value
    try:
        yield
    finally:
        if old is KeyError:
            dispatcher.targetoptions.pop("fastmath", None)
        else:
            dispatcher.targetoptions["fastmath"] = old


# ------------------------------------------------------------------------------------------------------------- G4.3a: the allocation scan (AC7 (1))
ALLOC_ATTRS = {"device_array", "device_array_like", "to_device", "pinned_array", "mapped_array"}
ALLOC_CTX = {"pinned", "mapped"}                    # numba.cuda.pinned(...) / numba.cuda.mapped(...): only when the base is a `cuda` name
LEDGER_MODULE = "parcels.gpu.cuda._ledger"
#: AC7 (1): "its allow-listed callers' pinned host buffers (listed in the test)". RT4 (MERGE_SPEC v1.50): the two host staging buffers of the reader are
#: page-locked (`cuda.pinned_array`), allocated at setup by the main thread in parcels.gpu.device._device. Nothing else is listed (AO3's output staging buffers
#: are ordinary host memory, v1.72 AO3).
PINNED_ALLOW = {"parcels.gpu.device._device": {"pinned_array"}}


def _dotted(node):
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        b = _dotted(node.value)
        return None if b is None else f"{b}.{node.attr}"
    return None


def alloc_sites(src: str) -> list[tuple[int, str]]:
    """(line, name) of every reference to a device / pinned / mapped allocation function in a module's text: `<x>.device_array`, `.device_array_like`, `.to_device`,
    `.pinned_array`, `.mapped_array` on any base, `<...>cuda.pinned` / `<...>cuda.mapped`, and a bare name imported from numba / numba.cuda under any alias.
    Docstrings and comments are not code."""
    tree = ast.parse(src)
    aliases = {}
    out = []
    for n in ast.walk(tree):
        if isinstance(n, ast.ImportFrom) and n.module and (n.module == "numba" or n.module.startswith("numba.")) and n.level == 0:
            for a in n.names:
                if a.name in ALLOC_ATTRS | ALLOC_CTX:
                    aliases[a.asname or a.name] = a.name
    for n in ast.walk(tree):
        if isinstance(n, ast.Attribute):
            base = _dotted(n.value) or ""
            if n.attr in ALLOC_ATTRS:
                out.append((n.lineno, n.attr))
            elif n.attr in ALLOC_CTX and base.split(".")[-1] == "cuda":
                out.append((n.lineno, f"cuda.{n.attr}"))
        elif isinstance(n, ast.Name) and n.id in aliases and isinstance(n.ctx, ast.Load):
            out.append((n.lineno, aliases[n.id]))
    return sorted(set(out))


def ledger_findings(files: dict, allow: dict | None = None) -> list[str]:
    """AC7 (1): "<module>:<line>: <name>" for every allocation site outside parcels.gpu.cuda._ledger and the allow-listed (module, function) pairs. `files` maps dotted
    module names to paths."""
    allow = PINNED_ALLOW if allow is None else allow
    out = []
    for mod, path in sorted(files.items()):
        if mod == LEDGER_MODULE:
            continue
        for line, name in alloc_sites(Path(path).read_text()):
            if name in allow.get(mod, set()):
                continue
            out.append(f"{mod}:{line}: {name}")
    return out


def gpu_source_files() -> dict:
    """Every .py file of src/parcels/gpu/** by dotted module name (a package's __init__ by the package name)."""
    root = REPO / "src"
    out = {}
    for p in sorted((root / "parcels" / "gpu").rglob("*.py")):
        rel = p.relative_to(root).with_suffix("")
        parts = list(rel.parts)
        if parts[-1] == "__init__":
            parts = parts[:-1]
        out[".".join(parts)] = p
    return out
