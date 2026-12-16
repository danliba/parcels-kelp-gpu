"""Helpers of the gpu suite (G4.1 files; P4-T4c; MERGE_SPEC v1.58 CR1-CR8, v1.65 F-C).

RULES OF THIS MODULE (tests/contract/conftest.py classify_failure, MERGE_SPEC v1.37 E5):
  * no assert / pytest.fail here: an AssertionError raised outside a tests/contract/**/test_*.py file is classified "other"
    (a test defect). Helpers return data or lists of problems; the test files assert. The one exception is p2lib.need
    (a missing fixture file is a failure, never a skip).
  * the interfaces are imported with plain imports (v1.27 binding rules), never importorskip; nothing here imports an
    implementation module or the kelp package.
  * fixtures are READ (F-C ~/data/golden/p4/cpu_ref, the p2 / p1 / p0 sets); tests never regenerate them.
  * tolerances: read from orchestra/contracts/tolerances.yaml (P4.G4.1.<entry>); no number of the contract is typed here
    (the structural constants of the fixtures, e.g. 60 segments of 14400 s, are p2lib's and F-C's).
  * no CPU reference is computed with the CPU build's step or execute (CR7): only input builders (Phase 1 functions, the CPU
    step mesh builder through p2lib), the CPU W twins, the CPU RNG twin, resolve_time_bracket / velocity_payload (pure Python) and
    derive_parcels_state.
"""
from __future__ import annotations

import contextlib
import functools
import gc
import json
import os
from pathlib import Path

import numpy as np

import p0lib
import p1lib
import p2lib
from p0lib import GOLDEN_ROOT, REPO

P4_ROOT = GOLDEN_ROOT / "p4"
CPU_REF = P4_ROOT / "cpu_ref"
P5X_ROOT = GOLDEN_ROOT / "p5x"                       # the fixw fixtures of P5X-O1b (frozen, D-262)
CPU_REF2 = P5X_ROOT / "cpu_ref_fixw"                 # F-C2: traj, resume, slots (TF9, TF10)
GPU_REF2 = P5X_ROOT / "gpu_ref_fixw"                 # F-G2 (TF14)
DEVICE_ENV = "PARCELS_KELP_DEVICE"
CAPACITY_ENV = "PARCELS_KELP_CAPACITY"
DT = p2lib.DT
DAY = 86400.0
STEPS_PER_DAY = 72
SEGMENT_S = p2lib.SEGMENT_S
N_SEG = 60
SUBSETS = p2lib.SUBSETS
HOURS = p2lib.HOURS
K = p1lib.K
SOA_NAMES = ("particle_id", "lon", "lat", "z", "kelp_status", "failure_reason", "slot_state", "elem", "state")


# ------------------------------------------------------------------------------------------------- tolerances
@functools.cache
def _tolerances() -> dict:
    import yaml
    text = (REPO / "orchestra" / "contracts" / "tolerances.yaml").read_text()
    return yaml.load(text, Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader))


def tol(entry: str, gate: str = "G4.1") -> dict:
    """tolerances.yaml P4.<gate>.<entry> (a dict with abs, rel, thresholds, ...)."""
    return _tolerances()["P4"][gate][entry]


def thresholds(entry: str) -> dict:
    """{"horizontal_m": {"median", "p95", "max"}, "vertical_m": {...}} of a P4.G4.1 entry (day10, cpu_to_gpu_resume)."""
    return tol(entry)["thresholds"]


# ------------------------------------------------------------------------------------------------- F-C loaders
def cref_path(rel: str) -> Path:
    return CPU_REF / rel


@functools.cache
def cref(rel: str) -> dict:
    """An F-C .npz as a dict of arrays (cached; read-only fixture)."""
    return p2lib._npz(cref_path(rel), f"F-C cpu_ref/{rel}")


def cref2_path(rel: str) -> Path:
    return CPU_REF2 / rel


@functools.cache
def cref2(rel: str) -> dict:
    """An F-C2 (continuity + fixw, ~/data/golden/p5x/cpu_ref_fixw) .npz as a dict of arrays (cached; read-only fixture)."""
    return p2lib._npz(cref2_path(rel), f"F-C2 cpu_ref_fixw/{rel}")


@functools.cache
def cref_json(rel: str) -> dict:
    p2lib.need(cref_path(rel), what=f"F-C cpu_ref/{rel}")
    return json.loads(cref_path(rel).read_text())


# ------------------------------------------------------------------------------------------------- bit comparison
def bits64(a) -> np.ndarray:
    """uint64 view of float64 values (NaN by bit pattern, CR6)."""
    return np.ascontiguousarray(a, dtype=np.float64).view(np.uint64)


def same_bits(a, b) -> bool:
    a, b = np.asarray(a), np.asarray(b)
    if a.shape != b.shape or a.dtype != b.dtype:
        return False
    return a.tobytes() == b.tobytes()


def n_bit_identical(lon_a, lat_a, z_a, lon_b, lat_b, z_b) -> int:
    ok = (bits64(lon_a) == bits64(lon_b)) & (bits64(lat_a) == bits64(lat_b)) & (bits64(z_a) == bits64(z_b))
    return int(ok.sum())


def differing(a, b) -> np.ndarray:
    """Boolean mask of float64 values whose bit patterns differ."""
    return bits64(a) != bits64(b)


# ------------------------------------------------------------------------------------------------- CR2 matching
def match_problems(got_ids, ref_ids) -> list[str]:
    """CR2: every reference id must be present in the result (count equal), extra ids fail; the order of the ids is free."""
    got, ref = np.asarray(got_ids), np.asarray(ref_ids)
    miss = np.setdiff1d(ref, got)
    extra = np.setdiff1d(got, ref)
    out = []
    if len(miss):
        out.append(f"missing ids: {miss[:10].tolist()} ({len(miss)})")
    if len(extra):
        out.append(f"extra ids: {extra[:10].tolist()} ({len(extra)})")
    if len(got) != len(ref):
        out.append(f"count {len(got)} != reference {len(ref)}")
    return out


def by_id(state: dict, ids) -> dict:
    """The arrays of `state` (a dict with a "particle_id" array) reordered to ascending `ids` (every id must be present)."""
    pid = np.asarray(state["particle_id"])
    order = np.argsort(pid, kind="stable")
    pos = np.searchsorted(pid[order], ids)
    sel = order[pos]
    return {k: np.asarray(v)[sel] for k, v in state.items()}


# ------------------------------------------------------------------------------------------------- CR3 / CR4 / CR6
def stats_hv(h, v) -> dict:
    """median, p95 (linear), max of h and v (p0lib.stats), plus n."""
    sh, sv = p0lib.stats(h), p0lib.stats(v)
    return {"h": sh, "v": sv}


def threshold_problems(s: dict, thr: dict) -> list[str]:
    """Statistics above the thresholds of a P4.G4.1 entry ({"horizontal_m": {...}, "vertical_m": {...}})."""
    out = []
    for q, key in (("h", "horizontal_m"), ("v", "vertical_m")):
        for stat in ("median", "p95", "max"):
            if not s[q][stat] <= thr[key][stat]:
                out.append(f"{q} {stat} {s[q][stat]:.6g} m > {thr[key][stat]} m")
    return out


def code_mismatches(st_a, fr_a, st_b, fr_b) -> np.ndarray:
    return (np.asarray(st_a) != np.asarray(st_b)) | (np.asarray(fr_a) != np.asarray(fr_b))


def nonfinite_problems(lon, lat, z, allowed_nonfinite=None) -> list[str]:
    """CR6: separation entries need finite positions on both sides (except the R31 ids in allowed_nonfinite)."""
    bad = ~(np.isfinite(lon) & np.isfinite(lat) & np.isfinite(z))
    if allowed_nonfinite is not None:
        bad &= ~allowed_nonfinite
    return [f"{int(bad.sum())} non-finite positions"] if bad.any() else []


def masks_main_edges() -> dict:
    return p2lib.subset_masks()


# ------------------------------------------------------------------------------------------------- KELP-path state
def state_by_id(pset, cols=("lon", "lat", "z", "kelp_status", "failure_reason", "state")) -> dict:
    """kelp_state(pset) of the live slots (particle_id >= 0), copies, ascending particle_id."""
    import parcels.kelp.run.interfaces as ri
    soa = ri.kelp_state(pset)
    live = np.nonzero(soa.particle_id >= 0)[0]
    order = live[np.argsort(soa.particle_id[live], kind="stable")]
    out = {"particle_id": np.array(soa.particle_id[order], np.int64)}
    for c in cols:
        out[c] = np.array(getattr(soa, c)[order])
    return out


def soa_columns(pset, names=SOA_NAMES) -> dict:
    """Copies of the host SoA columns of kelp_state (every slot, slot order)."""
    import parcels.kelp.run.interfaces as ri
    soa = ri.kelp_state(pset)
    return {n: np.array(getattr(soa, n)) for n in names}


# ------------------------------------------------------------------------------------------------- environment
@contextlib.contextmanager
def env_vars(**kv):
    """Set (str) or remove (None) environment variables for the block and restore them after."""
    saved = {k: os.environ.get(k) for k in kv}
    try:
        for k, v in kv.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = str(v)
        yield
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


@contextlib.contextmanager
def gpu_run_env(tmp_path, capacity=None, **cfg_keys):
    """The GPU run environment of every G4.1 run (orchestra gates.yaml P4 header): the DEFAULT run config (mesh + continuity + fixw, written
    explicitly, WD1 / WD5; extra keys such as on_exhausted = "cycle" override or add) in a TOML file named by PARCELS_KELP_CONFIG,
    PARCELS_KELP_DEVICE = "cuda", PARCELS_KELP_CAPACITY = capacity (None: unset, the GPU default plan). A PX5 test that needs the parity pair
    passes the one parity mapping, `gpu_run_env(tmp, **p2lib.PARITY)` (WD5: no second helper)."""
    cfg = p2lib.default_config(Path(tmp_path), **cfg_keys)
    with p2lib.kelp_env(config=cfg), env_vars(**{DEVICE_ENV: "cuda", CAPACITY_ENV: capacity}):
        yield cfg


def device_name_of_run() -> str:
    """resolve_device() of the current environment: "cuda" inside gpu_run_env. The first call of every run-path test, so a
    build without the device module fails here (stub) before minutes of stepping."""
    from parcels.gpu.device.interfaces import resolve_device
    return resolve_device()


# ------------------------------------------------------------------------------------------------- GPU mesh / records
@functools.cache
def gpu_step_mesh():
    """The GPU build_step_mesh of the derived Peru mesh (cached for the session; creates the context)."""
    import parcels.gpu.cuda.interfaces as ci
    return ci.build_step_mesh(p2lib.get_mesh())


DEVICE_CACHES: list = []                # functools.cache'd callables of test modules that hold device objects


def register_device_cache(fn):
    """Decorator: a functools.cache'd function whose cached values hold device objects; cleared by drop_device_caches."""
    DEVICE_CACHES.append(fn)
    return fn


def drop_device_caches() -> None:
    """Forget every device object this module and the registered test-module caches hold (before a context is closed)."""
    gpu_step_mesh.cache_clear()
    for fn in DEVICE_CACHES:
        fn.cache_clear()
    gc.collect()


def release_parent_context() -> None:
    """CX5 / GS2: before a child process creates its own context, drop the cached device objects and close the parent's context
    (if numba.cuda was imported at all). The next use of the device in this process creates a fresh context."""
    import sys
    drop_device_caches()
    if "numba.cuda" in sys.modules:
        import parcels.gpu.device.interfaces as _di        # RL4 (v1.80, D-213): the check, outside any try; if it raises, no close
        getattr(_di, "ensure_reader_threads_stopped", lambda: None)()
        try:
            sys.modules["numba.cuda"].close()
        except Exception:
            pass


def cuda_module():
    """numba.cuda (imported lazily; parcels.gpu.cuda, imported by the conftest, has applied the NumPy shim)."""
    from numba import cuda
    return cuda


def cpu_record(record: int, source: str, surface: str):
    """CPU reference of one W10 record for a WSource x WSurface pair, from Phase 1 functions only (input builder, CR7):
    (u, v, w, w_file_up) float64, float64, float64, float32 (None for CONTINUITY). source in {"CONTINUITY", "FILE"}, surface in
    {"FIXW", "RESIDUAL"}."""
    from parcels.gpu import interfaces as gi
    from parcels.kelp import interfaces as ki
    m = p2lib.get_mesh()
    d, H = p2lib.seam_dh()
    u, v = ki.face_velocities(p2lib.W10["U"], p2lib.W10["V"], record, m)
    sf = getattr(gi.WSurface, surface)
    if source == "CONTINUITY":
        fu, fv = ki.face_fluxes(u, v, m)
        wc = gi.w_from_continuity(fu, fv, m.area, m.nlev)
        return u, v, gi.w_at_seam(wc, None, gi.WSource.CONTINUITY, sf, d, H, m.nlev), None
    w_file = p1lib.file_w_seam_input(record)
    return u, v, gi.w_at_seam(None, w_file.copy(), gi.WSource.FILE, sf, d, H, m.nlev), w_file


def wsource(name: str):
    from parcels.gpu import interfaces as gi
    return getattr(gi.WSource, name)


def wsurface(name: str):
    from parcels.gpu import interfaces as gi
    return getattr(gi.WSurface, name)


def upload_record(gmesh, record: int, source: str, surface: str, stream=None):
    """Load one W10 record into a one-slot ring through the GPU `load_record` (the run path's loader, RT5): the float32 inputs are
    the CPU record's u, v narrowed back (exact: they are widened float32 values). Returns (slot, u32, v32, w_staging) after the
    stream is synchronised."""
    import parcels.gpu.cuda.interfaces as ci
    cuda = cuda_module()
    u, v, _, w_file = cpu_record(record, source, surface)
    u32, v32 = u.astype(np.float32), v.astype(np.float32)
    shape = u32.shape
    file_w = source == "FILE"
    slots, w_staging = ci.allocate_record_slots(1, shape[0], shape[1], shape[2], file_w=file_w)
    stream = stream or cuda.stream()
    ci.load_record(slots[0], record, u32, v32, gmesh, wsource(source), wsurface(surface), stream,
                   w_file_up=(w_file if file_w else None), w_staging=w_staging)
    stream.synchronize()
    return slots[0], u32, v32, w_staging


def dev_to_host(arr) -> np.ndarray:
    return arr.copy_to_host()


# ------------------------------------------------------------------------------------------------- time bracket / records
def file_times() -> np.ndarray:
    return p2lib.W10_TIMES.copy()


def bracket_records(t: float, direction: int, on_exhausted: str):
    """The record set {idx_a, idx_b} of the CPU's bracket at time t (resolve_time_bracket)."""
    import parcels.kelp.run.interfaces as ri
    b = ri.resolve_time_bracket(float(t), file_times(), on_exhausted, direction)
    return None if b is None else (int(b.idx_a), int(b.idx_b))


def window_records(t_start: float, dt: float, n_steps: int, on_exhausted: str) -> list[int]:
    """Every record that appears in a bracket at the start of one of the n_steps steps, in first-appearance order."""
    d = 1 if dt > 0 else -1
    seen: list[int] = []
    for n in range(n_steps):
        br = bracket_records(t_start + n * dt, d, on_exhausted)
        for r in br:
            if r not in seen:
                seen.append(r)
    return seen


def next_record_after(t_start: float, dt: float, n_steps: int, on_exhausted: str):
    """RT3's record after a run's last bracket: the record that enters the bracket at the next bracket change, found with the
    CPU's resolve_time_bracket for the step times t_last + n * dt, n = 1, 2, ... (stop mode past the last record: None)."""
    d = 1 if dt > 0 else -1
    t_last = t_start + (n_steps - 1) * dt
    cur = set(bracket_records(t_last, d, on_exhausted))
    for n in range(1, 4 * len(file_times()) * STEPS_PER_DAY):
        br = bracket_records(t_last + n * dt, d, on_exhausted)
        if br is None:
            return None
        if set(br) != cur:
            new = set(br) - cur
            return sorted(new)[0] if new else None
    return None


# ------------------------------------------------------------------------------------------------- output file rows (SC1 / SC2)
def read_rows(path) -> dict:
    """All rows of a Parquet output file as {column: numpy array}."""
    import pyarrow.parquet as pq
    tab = pq.ParquetFile(str(path)).read()
    return {n: tab.column(n).to_numpy() for n in tab.column_names}


def pairs_by_time(rows: dict, n_ids: int, t_release, times) -> tuple[np.ndarray, np.ndarray]:
    """(status, reason) (n_ids, len(times)) int16 per id and output time from the file rows; (4, 0) where an id has no row and
    the time is before its release (v1.40 SC1); -1 marks a missing row."""
    tix = {float(t): k for k, t in enumerate(times)}
    st = np.full((n_ids, len(times)), -1, np.int16)
    fr = np.full((n_ids, len(times)), -1, np.int16)
    for tt, pp, s, r in zip(rows["t"].tolist(), rows["particle_id"].tolist(), rows["kelp_status"].tolist(),
                            rows["failure_reason"].tolist()):
        k = tix.get(float(tt))
        if k is not None and 0 <= int(pp) < n_ids:
            st[int(pp), k], fr[int(pp), k] = s, r
    for k, t in enumerate(times):
        pre = (st[:, k] == -1) & (t < np.asarray(t_release))
        st[pre, k], fr[pre, k] = 4, 0
    return st, fr


def pair_counts(st: np.ndarray, fr: np.ndarray) -> np.ndarray:
    counts = np.zeros((st.shape[1], 5, 5), np.int64)
    for k in range(st.shape[1]):
        np.add.at(counts[k], (st[:, k], fr[:, k]), 1)
    return counts


# ------------------------------------------------------------------------------------------------- device SoA discovery
def live_device_soas() -> list:
    """Every DeviceSoA instance alive in this process (HD1 / DS2 / DS3 tests download the run path's device columns; the
    contract has no accessor for the DeviceSoA of a set, so it is found among the live objects)."""
    import parcels.gpu.cuda.interfaces as ci
    return [o for o in gc.get_objects() if isinstance(o, ci.DeviceSoA)]


def download_device_columns(dsoa) -> dict:
    names = ("particle_id", "lon", "lat", "z", "kelp_status", "failure_reason", "slot_state", "elem", "state")
    return {n: getattr(dsoa, n).copy_to_host() for n in names}


# ------------------------------------------------------------------------------------------------- scratch device SoA
def make_host_soa(capacity: int, lon, lat, z, status, reason, slot_state, particle_id=None):
    """A host KelpParticleSoA of `capacity` slots (allocate_soa) with the first len(lon) slots filled (positions float64,
    codes int8, slot_state uint8 values as given, particle_id = slot index unless given)."""
    import parcels.kelp.run.interfaces as ri
    soa = ri.allocate_soa(capacity)
    n = len(lon)
    soa.lon[:n], soa.lat[:n], soa.z[:n] = lon, lat, z
    soa.kelp_status[:n], soa.failure_reason[:n] = status, reason
    soa.slot_state[:n] = slot_state
    soa.particle_id[:n] = np.arange(n, dtype=np.int64) if particle_id is None else particle_id
    return soa


def step_inputs(hour: int):
    """The PARITY step inputs (WD5, PX2): (state dict of F-P start_h<hour>, vel, vel_next, dt_to_next) with the CPU RecordVelocity (RESIDUAL)
    of its idx_vel / idx_vel_next. Only the tests of PX5 call it."""
    s = p2lib.start_state(hour)
    vel = p2lib.record_velocity(int(s["idx_vel"]))
    nxt = int(s["idx_vel_next"])
    return s, vel, (None if nxt < 0 else p2lib.record_velocity(nxt)), float(s["dt_to_next"])
