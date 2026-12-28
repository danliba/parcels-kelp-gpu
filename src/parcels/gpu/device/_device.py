"""KELP device choice, device-memory plan, prefetch / launch statistics and the season capacity helper
(implementation of ``parcels.gpu.device.interfaces``; MERGE_SPEC v1.47 DM5, DM6, v1.49 DS7, v1.50 RT4, v1.51 AS1-AS3,
v1.53 CX1, v1.62 BH6, BH7, v1.63 CS1-CS3, v1.64 PB5).

This module is host-only: it imports neither ``numba.cuda`` nor ``parcels.gpu.cuda`` at module level (CX1), and it does not
import its own interfaces module (DM6). The device name and total memory of a non-dry plan are read lazily, inside
``plan_device_memory``, only when the run path passes ``device_free``.

The GPU run path (P4-I1b) lives here as ``_GpuSet`` (one per GPU set, kept as ``run.gpu`` of the set's run state): the device
plan and allocations, the two streams, the transfers with their HD2 / HD4 accounting, the record prefetcher (RT2-RT7: the reader
thread ``parcels-kelp-prefetch``, two staging buffers, the ring) and the launch timings (PB5). ``parcels.gpu.cuda`` and
``numba.cuda`` are imported lazily, only inside its methods (CX1). The accessors of this module read the set's ``_GpuSet``.

Season capacity (CS1-CS3). The GPU build has a fixed capacity (no growth path, SL5, SL8). For release steps r_i (the release
times divided by the signed dt, counted from the run start, SL2), deletion steps d_i = r_i + ceil(lifetime / |dt|) (infinite
without a lifetime kernel) and L = floor(86400 / |dt|) (the release look-ahead), the slots in use after the release write of step
n are occupancy(n) = #{i : r_i <= n + L and d_i > n}; C_min = max_n occupancy(n); the recommended
``PARCELS_KELP_CAPACITY`` is C = ceil((1 + margin) * C_min), B1's margin being 0.25. Daily releases of R particles with a
lifetime of T whole days give C_min = R * (T + 1) (100 per day, T = 2: 300, C = 375). ``season_capacity`` computes it. A capacity C
is feasible on the GPU iff the dry plan fits: 47 * C + depth * record_bytes + static <= 4.5e9 B (CS2), which on Peru with statics
<= 0.5 GB is about 25 M slots with the BH7 reservations (139 B). A season run sets ``PARCELS_KELP_CAPACITY`` to C before its first
execute; the plan then accepts it or refuses before any allocation (AS2).
"""
from __future__ import annotations

import dataclasses
import math
import os
import queue
import threading
import time
import weakref
from dataclasses import dataclass
from types import SimpleNamespace
from typing import Mapping, Sequence

import numpy as np

#: Environment variable choosing the build (DM5). Mirrors the constant of the interfaces module (not bound).
DEVICE_ENV = "PARCELS_KELP_DEVICE"
CAPACITY_ENV = "PARCELS_KELP_CAPACITY"
BUDGET_BYTES = 4_500_000_000
B1_CAPACITY = 2_500_000
RING_DEPTH = 4
RING_DEPTH_MIN = 3
SLOT_BYTES_MAX = 140                    # B2
SLOT_BYTES_TARGET = 150                 # input 7
_TRACER_NAMES = ("temp", "salt")
#: Bytes per slot of the biology columns (MERGE_SPEC v1.83 BS10; the interfaces constant, not bound).
BIOLOGY_SLOT_BYTES: dict = {
    "bio_stage": 1, "bio_cause": 1, "bio_age_steps": 4, "bio_stage_steps": 4, "bio_length": 8, "bio_out_steps": 2,
    "bio_temperature": 4,
}
_BIOLOGY_BYTES_SUM = sum(BIOLOGY_SLOT_BYTES.values())

#: Per-slot byte table of the device SoA and the launch list (DS7). A plain dict, read at every plan.
SLOT_BYTE_TABLE: dict = {
    "particle_id": 8, "lon": 8, "lat": 8, "z": 8, "kelp_status": 1, "failure_reason": 1, "slot_state": 1,
    "elem": 4, "state": 4, "launch_list": 4,
}
#: Bytes per slot reserved but not allocated in Phase 4 (BH7): output staging (Phase 5) and biology (Phase 6).
SLOT_RESERVATIONS: dict = {"output_staging": 68, "biology": 24}


# ===================================================================================================== resolve_device
def resolve_device(environ: Mapping[str, str] | None = None) -> str:
    """The build a KELP-path run uses (DM5): DEVICE_ENV unset -> "cpu"; "cpu" or "cuda" -> that value; anything else
    (including "" and "CUDA") -> ValueError naming the variable and the value. Makes no CUDA call."""
    env = os.environ if environ is None else environ
    if DEVICE_ENV not in env:
        return "cpu"
    value = env[DEVICE_ENV]
    if value not in ("cpu", "cuda"):
        raise ValueError(f"{DEVICE_ENV} = {value!r}: must be 'cpu' or 'cuda' (exact, lower case; MERGE_SPEC v1.47 DM5)")
    return value


# ==================================================================================================== the memory plan
@dataclass(frozen=True)
class DeviceMemoryPlan:
    """The sizing plan of a GPU set (MERGE_SPEC v1.51 AS1-AS3, v1.49 DS7, v1.62 BH7); see the interfaces module for the
    field meanings. Logged once per set at setup and returned by ``kelp_device_plan(pset)``."""

    capacity: int
    capacity_source: str
    ring_depth: int
    bytes_per_slot: Mapping[str, int]
    soa_bytes: int
    index_bytes: int
    staging_bytes: int
    record_bytes: int
    ring_bytes: int
    static_bytes: Mapping[str, int]
    total_bytes: int
    budget_bytes: int
    device_name: str | None
    device_total_bytes: int | None
    device_free_bytes: int | None
    tracers: tuple
    reserved_per_slot: Mapping[str, int]


def _plan_capacity(capacity_request):
    if capacity_request is None:
        env = os.environ
        if CAPACITY_ENV in env:
            value = env[CAPACITY_ENV]
            if not (isinstance(value, str) and value.isascii() and value.isdecimal()) or int(value) < 1:
                raise ValueError(f"{CAPACITY_ENV} = {value!r}: must be a decimal integer >= 1 (the SoA capacity of the "
                                 f"KELP path, MERGE_SPEC v1.33 SL5)")
            return int(value), "environment"
        return B1_CAPACITY, "default"
    if isinstance(capacity_request, bool) or not isinstance(capacity_request, (int, np.integer)) or capacity_request < 1:
        raise ValueError(f"plan_device_memory: capacity_request must be None or an integer >= 1, got {capacity_request!r}")
    return int(capacity_request), "checkpoint"


def plan_device_memory(capacity_request: int | None, record_shape: tuple[int, int, int],
                       static_bytes: Mapping[str, int], w_source, budget: int = BUDGET_BYTES,
                       device_free: int | None = None, tracers: Sequence[str] = (),
                       biology: bool = False) -> DeviceMemoryPlan:
    """Plan the device memory of a GPU set without allocating (MERGE_SPEC v1.51 AS1-AS3, v1.49 DS7, v1.62 BH6, BH7; with
    ``biology`` v1.83 BS10, v1.89 KZ7, v1.95 IF5 (1))."""
    from parcels.gpu import interfaces as gi

    tracers = tuple(tracers)
    names = _TRACER_NAMES + ("kz",) if biology else _TRACER_NAMES
    if len(set(tracers)) != len(tracers) or any(t not in names for t in tracers):
        raise ValueError(f"plan_device_memory: tracers must be distinct names from {names}, got {tracers!r} "
                         f"(MERGE_SPEC v1.62 BH6)")
    capacity, source = _plan_capacity(capacity_request)
    K, ny, nx = (int(a) for a in record_shape)

    table = dict(SLOT_BYTE_TABLE)                                   # read at every call (v1.49 DS7)
    reserved = dict(SLOT_RESERVATIONS)                              # read at every call (v1.62 BH7)
    if biology:                                                     # BS10: the reservation is the columns' own space
        table.update(BIOLOGY_SLOT_BYTES)
        reserved["biology"] = 0
    per_slot = int(sum(table.values()))
    reserved_sum = int(sum(reserved.values()))
    allocated_desc = ", ".join(f"{k} {v}" for k, v in table.items())
    reserved_desc = ", ".join(f"{k} {v}" for k, v in reserved.items())
    for bound, what in ((SLOT_BYTES_MAX, "B2 (<= 140)"), (SLOT_BYTES_TARGET, "input 7 (<= 150)")):
        if per_slot + reserved_sum > bound:
            raise ValueError(f"the bytes per slot exceed {what}: allocated {per_slot} B ({allocated_desc}) + reserved "
                             f"{reserved_sum} B ({reserved_desc}) = {per_slot + reserved_sum} B (MERGE_SPEC v1.49 DS7, "
                             f"v1.62 BH7)")

    launch = int(table.get("launch_list", 0))
    soa_bytes = (per_slot - launch) * capacity
    index_bytes = launch * capacity
    staging_bytes = 0
    kny = K * ny * nx
    record_bytes = 4 * 2 * kny + 8 * (K + 1) * ny * nx + 4 * kny * len(tracers)
    if "kz" in tracers:
        record_bytes += 4 * ny * nx                                 # KZ7: kz_nsub of the ring slot
    file_w = 4 * kny if w_source is gi.WSource.FILE else 0
    static = {str(k): int(v) for k, v in dict(static_bytes).items()}
    static_sum = int(sum(static.values()))

    def total_at(depth):
        return soa_bytes + index_bytes + staging_bytes + depth * record_bytes + file_w + static_sum

    if total_at(RING_DEPTH) <= budget:
        depth = RING_DEPTH
    elif total_at(RING_DEPTH_MIN) <= budget:
        depth = RING_DEPTH_MIN
    else:
        raise ValueError(f"the device memory plan does not fit: capacity {capacity} (source {source}), soa {soa_bytes} B, "
                         f"index {index_bytes} B, staging {staging_bytes} B, record {record_bytes} B x depth "
                         f"{RING_DEPTH_MIN} (+ file W {file_w} B) = {RING_DEPTH_MIN * record_bytes + file_w} B, static "
                         f"{static_sum} B, total {total_at(RING_DEPTH_MIN)} B > budget {budget} B (MERGE_SPEC v1.51 AS2)")
    total = total_at(depth)
    if device_free is not None and device_free < total:
        raise ValueError(f"the device has {device_free} B free but the plan needs {total} B (capacity {capacity}, depth "
                         f"{depth}; MERGE_SPEC v1.51 AS2)")

    name = dev_total = dev_free = None
    if device_free is not None:                                     # GPU path only: read the current context (lazy)
        import parcels.gpu.cuda  # noqa: F401  (NumPy compatibility shim, DM7)
        from numba import cuda
        from parcels.gpu.cuda._context import ensure_live_context

        ensure_live_context()                                       # D-134: repair a context destroyed by numba.cuda.close()
        dev = cuda.get_current_device()
        name = dev.name.decode() if isinstance(dev.name, bytes) else str(dev.name)
        dev_total = int(cuda.current_context().get_memory_info().total)
        dev_free = int(device_free)
    return DeviceMemoryPlan(
        capacity=capacity, capacity_source=source, ring_depth=depth, bytes_per_slot=table, soa_bytes=soa_bytes,
        index_bytes=index_bytes, staging_bytes=staging_bytes, record_bytes=record_bytes,
        ring_bytes=depth * record_bytes + file_w, static_bytes=static, total_bytes=total, budget_bytes=int(budget),
        device_name=name, device_total_bytes=dev_total, device_free_bytes=dev_free, tracers=tracers,
        reserved_per_slot=reserved)


# ====================================================================================================== statistics
@dataclass(frozen=True)
class PrefetchStats:
    """Counters and waits of the record pipeline and the SoA transfers of one GPU set, and its record load order (RT2-RT6,
    RT8, HD2, HD4). A copy, returned by ``kelp_prefetch_stats(pset)``; see the interfaces module for the fields."""

    pinned: bool
    cold: int
    late_count: int
    late_total_s: float
    late_max_s: float
    missing: int
    wait_s: tuple
    transfers: Mapping[str, tuple]
    loads: tuple[int, ...]


@dataclass(frozen=True)
class LaunchStats:
    """Run-path kernel launch timings of one GPU set (TM2, TM3, LT1, PB5); see the interfaces module for the fields."""

    launches: tuple
    jit_s: Mapping[str, float]


def _gpu_of(pset, what: str):
    run = vars(pset).get("_kelp")
    if run is None or getattr(run, "device", "cpu") != "cuda" or getattr(run, "gpu", None) is None:
        raise ValueError(f"{what}: this ParticleSet has not run on the KELP path with device 'cuda' (the set's device is "
                         f"{'unknown: it has not run on the KELP path' if run is None else getattr(run, 'device', 'cpu')!r})")
    return run.gpu


def kelp_device_plan(pset) -> DeviceMemoryPlan:
    """The plan a GPU set was set up with (AS3). ValueError if the set has not run on the KELP path with device "cuda"."""
    return _gpu_of(pset, "kelp_device_plan").plan


def kelp_device_memory(pset):
    """The allocation ledger at the call, for a set that ran on the GPU path (AS4, AS5). ValueError on a CPU set."""
    _gpu_of(pset, "kelp_device_memory")
    from parcels.gpu.cuda import interfaces as ci
    return ci.device_memory_usage()


def kelp_prefetch_stats(pset) -> PrefetchStats:
    """A copy of the GPU set's PrefetchStats (RT4-RT6, HD2, HD4). ValueError on a CPU set."""
    return _gpu_of(pset, "kelp_prefetch_stats").prefetch_stats()


def kelp_launch_stats(pset) -> LaunchStats:
    """A copy of the GPU set's LaunchStats (LT1, PB5). ValueError on a CPU set."""
    return _gpu_of(pset, "kelp_launch_stats").launch_stats()


# =================================================================================================== season_capacity
def season_capacity(release_times, lifetime: float, dt: float, margin: float = 0.25) -> int:
    """Recommended ``PARCELS_KELP_CAPACITY`` for a release schedule (MERGE_SPEC v1.63 CS1-CS3); see the module docstring.
    Pure Python / NumPy."""
    t = np.asarray(release_times, dtype=np.float64).reshape(-1)
    dt = float(dt)
    if not math.isfinite(dt) or dt == 0.0 or dt != float(int(dt)):
        raise ValueError(f"season_capacity: dt must be a nonzero whole number of seconds, got {dt!r} (MERGE_SPEC v1.63 CS3)")
    if not (float(margin) >= 0.0):
        raise ValueError(f"season_capacity: margin must be >= 0, got {margin!r} (MERGE_SPEC v1.63 CS3)")
    life = float(lifetime)
    if math.isnan(life) or life < 0.0:
        raise ValueError(f"season_capacity: lifetime must be >= 0 s or math.inf, got {lifetime!r}")
    if t.size == 0:
        raise ValueError("season_capacity: release_times is empty")
    if not np.all(np.isfinite(t)):
        raise ValueError("season_capacity: release_times must be finite")
    a = abs(dt)
    steps = t / dt
    off = np.mod(t, a) != 0.0
    if off.any():
        raise ValueError(f"season_capacity: the release times {t[off][:5].tolist()} are off the step grid of dt = {dt} s "
                         f"(MERGE_SPEC v1.16 T5)")
    r = np.rint(steps).astype(np.int64)
    r = r - r.min()
    big = math.isinf(life)
    life_steps = 0 if big else int(math.ceil(life / a))
    horizon = int(math.floor(86400.0 / a))
    starts = r - horizon                                              # occupancy(n) counts i with start_i <= n < d_i
    pts = [starts]
    wts = [np.ones(starts.shape, dtype=np.int64)]
    if not big:
        pts.append(r + life_steps)
        wts.append(-np.ones(starts.shape, dtype=np.int64))
    pts = np.concatenate(pts)
    wts = np.concatenate(wts)
    uniq, inv = np.unique(pts, return_inverse=True)
    delta = np.zeros(uniq.shape[0], dtype=np.int64)
    np.add.at(delta, inv, wts)
    c_min = int(np.cumsum(delta).max())
    return int(math.ceil((1.0 + float(margin)) * c_min))


# ====================================================================================================== reader hook
def read_record_host(ds, record: int, mesh, config, staging: Mapping[str, np.ndarray]) -> None:
    """The reader hook (MERGE_SPEC v1.50 RT4, RT6, v1.59 RR4; D-126): read one forcing record into the host staging buffers,
    in place. Pure host code; no CUDA call. The values are the CPU path's own: ``face_velocities_from_sgrid`` for "u" and "v",
    ``read_tsw(config.w_file, "vovecrtz", ...)`` for "w_file" (FILE only)."""
    from parcels.gpu import interfaces as gi
    from parcels.kelp import interfaces as ki
    from parcels.kelp.run import interfaces as ri

    u, v = ki.face_velocities_from_sgrid(ds, int(record), mesh)
    staging["u"][...] = u
    staging["v"][...] = v
    if config.w_source is gi.WSource.FILE:
        staging["w_file"][...] = ri.read_tsw(config.w_file, "vovecrtz", int(record), mesh)
    if "temp" in staging:                                       # TS1, BH6: the biology run's temperature record
        from parcels.gpu.bio import interfaces as bi

        st = config.biology
        staging["temp"][...] = bi.build_record_tracer(st.temperature_file, st.temperature_variable, int(record), mesh).temp
    return None


# ================================================================================================ the GPU run path (P4-I1b)
READER_THREAD = "parcels-kelp-prefetch"
STEP_KERNEL = "_kelp_step_kernel"
MAX_CHUNK = 262_144                                           # v1.60 LT2: the default chunk of ``device_step``
#: Bytes per slot of each device column of the SoA (DS1; their sum is 43). The launch list is counted apart (4 B per slot).
COLUMN_BYTES = {"particle_id": 8, "lon": 8, "lat": 8, "z": 8, "kelp_status": 1, "failure_reason": 1, "slot_state": 1,
                "elem": 4, "state": 4}
DEVICE_COLUMNS = tuple(COLUMN_BYTES)
JIT_SIGNATURE = "run_path_f32"                                # label of the run path's argument signature (PB5 jit_s keys)


def check_cuda_usable() -> None:
    """K3 (1), DM5: the run needs a usable CUDA device and driver. ValueError naming ``PARCELS_KELP_DEVICE`` and the CUDA error
    text, never a silent fallback to the CPU. Creates the context on the calling (main) thread (CX3)."""
    try:
        import parcels.gpu.cuda  # noqa: F401  (NumPy compatibility shim, DM7)
        from numba import cuda
        from parcels.gpu.cuda._context import ensure_live_context

        ensure_live_context()                                       # D-134
        cuda.current_context()
    except Exception as exc:                                                  # noqa: BLE001
        raise ValueError(f"{DEVICE_ENV}='cuda' but no usable CUDA device or driver: {type(exc).__name__}: {exc} "
                         f"(MERGE_SPEC v1.47 DM5; there is no silent fallback to the CPU build)") from exc


# The names of the static arrays FK5 uploads and their byte counts are the grid backend's (MERGE_SPEC v1.75 GB1 (2), GB4):
# ``GridBackend.static_bytes`` (NEMO: parcels.gpu.backend._registry), moved there unchanged from this module's ``static_bytes_of``.


class _ReaderState:
    """Shared flags of one reader thread: ``stop`` is set by ``_ask_to_leave`` (finalizer, check, exit handler), ``exited`` by the thread when it leaves."""

    def __init__(self):
        self.lock = threading.Lock()
        self.stop = False
        self.exited = False


def _kz_reader(settings, constants, mesh):
    """The Kz part of one read in file mode (KZ7), run on the reader thread after the reader hook: ``build_kz_record``
    (read, clean, sub-steps; no CUDA call) into the staging arrays "kz" and "kz_nsub"; returns (counts, n_capped). It holds
    no reference to the GPU set (the thread's arguments must not, D-212)."""
    def read(record, staging):
        from parcels.gpu.bio import interfaces as bi

        rec = bi.build_kz_record(settings.kz_file, settings.kz_variable, int(record), mesh, constants, settings)
        staging["kz"][...] = rec.kz
        staging["kz_nsub"][...] = rec.kz_nsub
        return rec.counts, rec.n_capped

    return read


def _reader_loop(state, req_q, res_q, ds, mesh, config, bufs, kz_read=None) -> None:
    """Body of the thread ``parcels-kelp-prefetch`` (RT4): reads the requested records into the staging buffers, one at a time.
    Makes no CUDA call. The hook is looked up at EVERY read as the module global ``read_record_host`` (RT4 (iii), D-127), so a
    patch of ``parcels.gpu.device._device.read_record_host`` reaches every read. A ``None`` item is a stop token: the thread leaves
    only if a stop was asked for and no read is queued (a later execute call may have cancelled the stop)."""
    while True:
        item = req_q.get()
        if item is None:
            with state.lock:
                if state.stop and req_q.empty():
                    state.exited = True
                    return
            continue
        record, bi = item
        try:
            read_record_host(ds, record, mesh, config, bufs[bi])
            kz_info = None if kz_read is None else kz_read(record, bufs[bi])
        except BaseException as exc:                                          # noqa: BLE001  (re-raised on the main thread)
            res_q.put((record, bi, exc, None))
        else:
            res_q.put((record, bi, None, kz_info))


READER_JOIN_TIMEOUT_S = 120.0                    # bound of every join of a reader thread (MERGE_SPEC v1.80 RL2, RL3, RL6; D-212, D-213)
READER_EXIT_STATUS = 70                          # exit status of a process that ends with a stuck reader thread (RL6; sysexits EX_SOFTWARE)


class _ReaderEntry:
    """One entry of the process-wide registry of reader threads (RL1): the thread, the serial number of its set, and what is needed to
    ask it to leave (stop flag with its lock, request queue). It never holds the set itself, so the set stays collectable (D-212).
    ``stuck`` is set when a bounded join ended with the thread alive; it stays for the rest of the process (OPEN-118 (c))."""

    __slots__ = ("thread", "state", "req_q", "set_no", "stuck")

    def __init__(self, thread, state, req_q, set_no):
        self.thread, self.state, self.req_q, self.set_no, self.stuck = thread, state, req_q, set_no, False


_READER_LOCK = threading.Lock()                  # guards the module globals below (RL1)
_READER_REGISTRY: list = []                      # _ReaderEntry, registered (alive) or stuck
_SET_SERIAL = [0]                                # count of GPU sets set up in this process (the ``GPU set <n>`` of every message)
_EXIT_HOOK = [False]                             # the atexit handler is registered once, at the first reader thread start (RL6)


def _next_set_serial() -> int:
    with _READER_LOCK:
        _SET_SERIAL[0] += 1
        return _SET_SERIAL[0]


def _emit_error(text: str) -> None:
    """One ERROR record on the ``parcels`` logger and the same text on stderr, flushed (skipped if stderr is None) (RL2)."""
    import sys
    from parcels._logger import logger

    logger.error(text)
    if sys.stderr is not None:
        try:
            sys.stderr.write(text + "\n")
            sys.stderr.flush()
        except Exception:                                                     # noqa: BLE001  (a closed stream must not hide the error)
            pass


def _ask_to_leave(entry) -> None:
    """Set the stop flag (under its lock) and put the stop token: a read in flight and the reads already queued complete first."""
    with entry.state.lock:
        entry.state.stop = True
    entry.req_q.put(None)


def _mark_stuck(entry, where: str) -> None:
    """The join ended with the thread alive: stuck for the rest of the process, one ERROR (E1) (RL2)."""
    with _READER_LOCK:
        entry.stuck = True
    _emit_error(f"KELP reader thread {READER_THREAD!r} (ident {entry.thread.ident}) of GPU set {entry.set_no} did not leave within "
                f"{READER_JOIN_TIMEOUT_S:g} s {where}; it may still write into the set's pinned staging buffers, so the CUDA context "
                f"must not be closed in this process (MERGE_SPEC v1.50 RT4, v1.53 CX5; D-213)")


def _join_entries(entries, where: str) -> None:
    """Ask each entry's thread to leave and join them all within one shared deadline of READER_JOIN_TIMEOUT_S; each one still alive
    becomes stuck (E1). Dead entries that are not stuck leave the registry. The lock is not held while joining."""
    live = [e for e in entries if e.thread is not threading.current_thread() and e.thread.is_alive()]
    for e in live:
        _ask_to_leave(e)
    deadline = time.monotonic() + READER_JOIN_TIMEOUT_S
    for e in live:
        e.thread.join(max(0.0, deadline - time.monotonic()))
    for e in live:
        if e.thread.is_alive():
            _mark_stuck(e, where)
    with _READER_LOCK:
        _READER_REGISTRY[:] = [e for e in _READER_REGISTRY if e.stuck or e.thread.is_alive()]


def _stuck_text() -> str:
    """The entries of E2 / E3: every stuck entry, alive or left since (OPEN-118 (c))."""
    with _READER_LOCK:
        stuck = [e for e in _READER_REGISTRY if e.stuck]
    return "; ".join(f"{READER_THREAD!r} (ident {e.thread.ident}) of GPU set {e.set_no} did not leave within {READER_JOIN_TIMEOUT_S:g} s "
                     f"and {'is still alive' if e.thread.is_alive() else 'has left since'}" for e in stuck)


def _refuse_if_stuck() -> None:
    """RL3 (1), RL5: raise E2 if a stuck entry exists; reads the entries only (no join, no wait)."""
    with _READER_LOCK:
        stuck = any(e.stuck for e in _READER_REGISTRY)
    if stuck:
        raise RuntimeError(f"KELP reader thread not stopped: {_stuck_text()}; numba.cuda.close() and new GPU work are refused in this "
                           f"process (MERGE_SPEC v1.50 RT4, v1.53 CX5; D-213)")


def ensure_reader_threads_stopped() -> None:
    """The closers' check (MERGE_SPEC v1.80 RL3, RL4; v1.50 RT4 (vi)-(viii), v1.53 CX5; D-213). Pure host code: no CUDA call, no
    CUDA import (CX1). (1) A stuck entry: raise at once. (2) Else every registered thread still alive is asked to leave and joined
    within one deadline of READER_JOIN_TIMEOUT_S; a thread alive at the deadline becomes stuck (E1) and the call raises. (3) Else
    return None. A live set whose thread left here starts a new one at its next execute call (``begin_execute``); no read is lost."""
    _refuse_if_stuck()
    with _READER_LOCK:
        entries = list(_READER_REGISTRY)
    _join_entries(entries, "in ensure_reader_threads_stopped()")
    _refuse_if_stuck()


def _finalize_set(box) -> None:
    """Finalizer of a ``_GpuSet`` (``weakref.finalize``; runs in garbage collection, or in the exit pass for a set alive at exit; it
    cannot raise into its caller): RL2. ``box`` is the set's ``{"entry": <its current reader entry>}``; it holds no reference to the
    set, and the entry is dropped from it here. A stuck, absent, dead or current thread: nothing to do."""
    entry = box.pop("entry", None)
    if entry is None or entry.stuck:
        return
    _join_entries([entry], "at the end of the set's life")


def _exit_handler() -> None:
    """RL6, registered with ``atexit`` at the first reader thread start (so it runs before ``weakref.finalize``'s own exit pass)."""
    with _READER_LOCK:
        entries = [e for e in _READER_REGISTRY if not e.stuck]
    _join_entries(entries, "at interpreter exit")
    with _READER_LOCK:
        any_stuck = any(e.stuck for e in _READER_REGISTRY)
    if not any_stuck:
        return
    import sys

    text = (f"KELP reader thread not stopped at interpreter exit: {_stuck_text()}; exiting with status {READER_EXIT_STATUS} without "
            f"closing the CUDA context (MERGE_SPEC v1.50 RT4, v1.53 CX5; D-213)")
    if sys.stderr is not None:
        try:
            sys.stderr.write(text + "\n")
        except Exception:                                                     # noqa: BLE001
            pass
    for stream in (sys.stdout, sys.stderr):
        if stream is not None:
            try:
                stream.flush()
            except Exception:                                                 # noqa: BLE001
                pass
    os._exit(READER_EXIT_STATUS)


def _register_reader(thread, state, req_q, set_no) -> "_ReaderEntry":
    """RL1: enter a started thread (dead entries that are not stuck are dropped); the exit handler is registered once (RL6)."""
    import atexit

    entry = _ReaderEntry(thread, state, req_q, set_no)
    with _READER_LOCK:
        _READER_REGISTRY[:] = [e for e in _READER_REGISTRY if e.stuck or e.thread.is_alive()]
        _READER_REGISTRY.append(entry)
        first = not _EXIT_HOOK[0]
        _EXIT_HOOK[0] = True
    if first:
        atexit.register(_exit_handler)
    return entry


def _biology_static_bytes(constants, ny: int, nx: int, n_axes: int) -> dict:
    """The named biology entries of the plan's static_bytes (MERGE_SPEC v1.95 IF5 (1), BS10): the failure-state counter and
    the DeviceBioTables arrays as allocated (an empty table holds one element); ``bio_t_axes``: float64 (nx + ny + K,)."""
    tables = {"lethal_bounds": np.float64, "lethal_cold": np.float64, "lethal_warm": np.float64,
              "migration_bounds_steps": np.int64, "day_depth_m": np.float64, "night_depth_m": np.float64}
    out = {"bio_nan_counter": 8}
    for name, dtype in tables.items():
        out[f"bio_{name}"] = max(1, int(np.asarray(getattr(constants, name)).size)) * np.dtype(dtype).itemsize
    out["bio_sunrise"] = 24 * ny * nx
    out["bio_sunset"] = 24 * ny * nx
    out["bio_t_axes"] = 8 * n_axes
    if constants.kz_mode == 0:
        out["bio_kz_nsub_const"] = 4 * ny * nx
    return out


def setup_gpu_set(*, mesh, host_step_mesh, config, ds, file_times, capacity_request, build_counts, t_run_start: float,
                  dt: float, backend=None, biology=None) -> "_GpuSet":
    """K3 / RD2 on the GPU (DM4): plan (before any allocation), the device SoA, the record ring, the GPU step mesh (statics) and the
    streams. The caller allocates the host mirror with ``plan.capacity`` and then calls ``upload_setup``. ValueError on a plan that
    does not fit. ``backend`` is the set's ``GridBackend`` (MERGE_SPEC v1.75 GB2; resolved here if None): the record shape and the
    static byte counts of the plan come from it. ``biology`` (a run with [biology]): (BiologyConstants, the constant-Kz
    sub-step counts); adds the biology columns, tables, counter and the ring slots' ``temp``."""
    _refuse_if_stuck()                                                        # RL5: before any allocation; the refused set gets no serial
    set_no = _next_set_serial()
    import parcels.gpu.cuda  # noqa: F401  (NumPy compatibility shim, DM7)
    from numba import cuda
    from parcels.gpu.cuda._context import ensure_live_context
    from parcels.gpu import interfaces as gi
    from parcels.gpu.cuda import interfaces as ci

    if backend is None:
        from parcels.gpu.backend import interfaces as bi

        backend = bi.resolve_grid_backend("nemo")
    K, ny, nx = (int(a) for a in backend.record_shape(mesh))
    ensure_live_context()                                                     # D-134
    free = int(cuda.current_context().get_memory_info().free)                 # creates the context on this (the main) thread
    static = backend.static_bytes(host_step_mesh)
    if biology is None:
        plan = plan_device_memory(capacity_request, (K, ny, nx), static, config.w_source, budget=BUDGET_BYTES,
                                  device_free=free)
    else:
        from parcels.gpu.bio._bio import t_axes_of

        t_axes = t_axes_of(mesh)                                              # TS2's axes (refuses before any allocation)
        static = {**static, **_biology_static_bytes(biology[0], ny, nx, t_axes.shape[0])}
        tracers = ("temp", "kz") if biology[0].kz_mode == 1 else ("temp",)          # KZ7
        plan = plan_device_memory(capacity_request, (K, ny, nx), static, config.w_source, budget=BUDGET_BYTES,
                                  device_free=free, tracers=tracers, biology=True)
    file_w = config.w_source is gi.WSource.FILE
    dsoa = ci.allocate_device_soa(plan.capacity)
    slots, w_staging = ci.allocate_record_slots(plan.ring_depth, K, ny, nx, file_w=file_w)
    step_mesh = ci.build_step_mesh(mesh)
    bio_launch = None
    kz_slots = ()
    if biology is not None:
        from parcels.gpu.cuda.bio import interfaces as gbi

        constants, kz_nsub = biology
        for s in slots:
            s.temp = ci.device_alloc((K, ny, nx), np.float32, "ring")
        if constants.kz_mode == 1:                                  # KZ7: the Kz ring, same depth and record index
            kz_slots = gbi.allocate_kz_slots(plan.ring_depth, K, ny, nx)
        bio_launch = gbi.BiologyLaunch(biology=gbi.allocate_device_biology(plan.capacity, np.float32),
                                       tables=gbi.upload_bio_tables(constants, kz_nsub, ny, nx, t_axes), constants=constants,
                                       scalars=None)
        bio_launch.nan_counter()                                    # allocated now: ledger == plan from the start
    gpu = _GpuSet(ci, cuda, plan, dsoa, slots, w_staging, step_mesh, (K, ny, nx), file_w, config, ds, mesh, file_times,
                  build_counts, t_run_start, dt, set_no=set_no)
    gpu.bio_launch = bio_launch
    gpu.kz_slots = tuple(kz_slots)
    gpu.backend = backend      # HOOK for P5-B1 (GB5): ``backend.device_module`` names the module of grid device functions that the
    return gpu                  # step-kernel factory takes (parcels.gpu.backend._registry.device_module_of imports it, GPU path only)


def plan_info_line(plan: DeviceMemoryPlan) -> str:
    """The INFO line of AS3, logged once per set."""
    return (f"KELP device plan: capacity={plan.capacity} source={plan.capacity_source} depth={plan.ring_depth} "
            f"total={plan.total_bytes} budget={plan.budget_bytes} per_slot={sum(plan.bytes_per_slot.values())}")


TRANSFER_CHUNK = 262_144                                       # slots per subset-transfer launch (the step kernel's chunk, LT2)


def _transfer_chunks(slots):
    """The ascending slot subset ``slots`` cut into pieces of at most TRANSFER_CHUNK (one timed transfer each, LT1)."""
    slots = np.asarray(slots)
    return [slots[i:i + TRANSFER_CHUNK] for i in range(0, slots.shape[0], TRANSFER_CHUNK)]


class _GpuSet:
    """The GPU state of one KELP-path ParticleSet (``run.gpu``): device SoA, record ring, streams, transfers, prefetcher, launch
    timings. Every CUDA call is made from the thread that built it (CX3); the reader thread only fills host staging buffers."""

    def __init__(self, ci, cuda, plan, dsoa, slots, w_staging, step_mesh, shape, file_w, config, ds, mesh, file_times,
                 build_counts, t_run_start, dt, set_no=0):
        self.ci, self.cuda = ci, cuda
        self._set_no = int(set_no)                              # the ``GPU set <n>`` of RL1's messages
        self.plan, self.dsoa, self.slots, self.w_staging, self.step_mesh = plan, dsoa, tuple(slots), w_staging, step_mesh
        self.shape, self.file_w, self.config, self.ds, self.mesh = tuple(shape), bool(file_w), config, ds, mesh
        self.file_times = np.asarray(file_times, dtype=np.float64)
        self.t_run_start, self.dt, self.on_exhausted = float(t_run_start), float(dt), config.on_exhausted
        self.owner = threading.get_ident()
        self.backend = None                                     # the set's GridBackend (set by setup_gpu_set; GB2)
        self.compute = cuda.stream()
        self.copy = cuda.stream()
        self.record_host_bytes = 4 * 2 * int(np.prod(self.shape)) + (4 * int(np.prod(self.shape)) if self.file_w else 0)
        if "temp" in plan.tracers:
            self.record_host_bytes += 4 * int(np.prod(self.shape))
        if "kz" in plan.tracers:
            self.record_host_bytes += 4 * int(np.prod(self.shape)) + 4 * self.shape[1] * self.shape[2]
        self.kz_slots: tuple = ()                               # DeviceKzSlots parallel to ``slots`` (Kz file mode, KZ7)
        self._kz_info: dict = {}                                # ring index -> (counts, n_capped) of a load not yet used
        self._kz_counted: list = []                             # loads used since the last take_kz_counts
        self.bio_launch = None                                  # BiologyLaunch of a set with [biology] (setup_gpu_set)
        self.bsoa = None                                        # the set's host BiologySoA (the mirror of its columns)
        self._bio_stale = False                                 # device columns newer than the host mirror
        # prefetcher state
        self.pinned, self.bufs = self._alloc_staging()
        self.buf_state = ["free", "free"]                       # "free" | "reading" | ("up", event)
        self._res_q: queue.Queue = queue.Queue()
        self._req_q: queue.Queue = queue.Queue()
        self._thread = None
        self._state = None
        self._reader_box: dict = {}                             # what the finalizer needs: the registry entry (never the set itself)
        self._reader_finalizer = weakref.finalize(self, _finalize_set, self._reader_box)   # D-212, RL2
        self._outstanding: dict = {}                            # record -> staging index of a requested, not yet uploaded read
        self.last_used = [-1] * len(self.slots)
        self._la_key = None
        self._la: tuple = ()
        self.build_counts = build_counts
        # statistics
        self.cold = 0
        self.late_count = 0
        self.late_total_s = 0.0
        self.late_max_s = 0.0
        self.missing = 0
        self.wait_s: list = []
        self.loads: list = []
        self._transfers: dict = {}
        self._launches: list = []
        self._open: list = []
        self._jit: dict = {}
        self._step_i = -1
        self._names = self._kernel_names()

    # ----------------------------------------------------------------------------------------------------- set-up helpers
    def _alloc_staging(self):
        keys = ("u", "v") + (("w_file",) if self.file_w else ()) + (("temp",) if "temp" in self.plan.tracers else ())
        shapes = {k: (self.shape, np.float32) for k in keys}
        if "kz" in self.plan.tracers:
            shapes["kz"] = (self.shape, np.float32)
            shapes["kz_nsub"] = (self.shape[1:], np.int32)
        try:
            return True, [{k: self.cuda.pinned_array(s, dtype=d) for k, (s, d) in shapes.items()} for _ in range(2)]
        except Exception as exc:                                              # noqa: BLE001  (RT4: pageable fallback + WARNING)
            from parcels._logger import logger

            logger.warning(f"KELP path: page-locked (pinned) host staging could not be allocated ({type(exc).__name__}: {exc}); "
                           f"using pageable host buffers (MERGE_SPEC v1.50 RT4); the results do not change")
            return False, [{k: np.zeros(s, dtype=d) for k, (s, d) in shapes.items()} for _ in range(2)]

    def _kernel_names(self) -> dict:
        names = {"step": STEP_KERNEL, "w": "_kelp_w_kernel", "gather": "_soa_gather_kernel", "scatter": "_soa_scatter_kernel"}
        try:
            listed = [k.name for k in self.ci.device_kernels()]
        except Exception:                                                     # noqa: BLE001
            return names
        low = {n: n.lower() for n in listed}
        for key in ("gather", "scatter"):
            hit = [n for n in listed if key in low[n]]
            if hit:
                names[key] = hit[0]
        skip = ("gather", "scatter", "rng", "hash", "uniform", "normal", "step", "probe")
        w = [n for n in listed if "w" in low[n] and not any(s in low[n] for s in skip)]
        if w:
            names["w"] = w[0]
        if "_w_record_kernel" in listed:                                      # the W kernel a record load compiles first
            names["w"] = "_w_record_kernel"
        return names

    def _w_overloads(self) -> int:
        """Specialisations held by every W kernel (``_w_*``): ``load_record`` launches a composite of them, and the one that
        compiles first need not be the one ``_names["w"]`` names (TM2)."""
        try:
            names = [k.name for k in self.ci.device_kernels() if k.name.startswith("_w_")]
        except Exception:                                                     # noqa: BLE001
            return self._overloads(self._names["w"])
        return sum(self._overloads(n) for n in names)

    def _overloads(self, name: str) -> int:
        try:
            return int(self.ci.kernel_overload_count(name))
        except Exception:                                                     # noqa: BLE001
            return 0

    def check_thread(self) -> None:
        if threading.get_ident() != self.owner:
            raise RuntimeError("a GPU set's execute must come from the thread that set it up: one CUDA context, one thread "
                               "(MERGE_SPEC v1.53 CX3)")

    # --------------------------------------------------------------------------------------------------------- accounting
    def _count(self, key: str, nbytes: int, n: int = 1) -> None:
        c = self._transfers.get(key)
        if c is None:
            self._transfers[key] = [n, int(nbytes)]
        else:
            c[0] += n
            c[1] += int(nbytes)

    def _record_launch(self, name, n, e0, e1, t0, compiled, t1) -> None:
        entry = [name, int(self._step_i), int(n), e0, e1, t0, bool(compiled), None, None]
        self._launches.append(entry)
        self._open.append(entry)
        if compiled:
            self._jit.setdefault(f"{name}:{JIT_SIGNATURE}", float(t1 - t0))

    def _resolve_launches(self, block: bool) -> None:
        """Turn the recorded event pairs into seconds (PB5): at the HD2 (vi) synchronisation (block False: only the pairs that are
        complete) or by an accessor (block True)."""
        still = []
        for e in self._open:
            e0, e1 = e[3], e[4]
            try:
                if block:
                    e1.synchronize()
                elif not e1.query():
                    still.append(e)
                    continue
                e[7] = float(self.cuda.event_elapsed_time(e0, e1)) / 1000.0
            except Exception:                                                 # noqa: BLE001
                e[7] = 0.0
            e[8] = max(time.perf_counter() - e[5], 1e-9)
            e[3] = e[4] = None
        self._open = still

    def _timed_transfer(self, kind: str, n: int, call) -> None:
        """Run a subset transfer with events around it on the default stream; the compute stream is synchronised first so the
        event time is the transfer's, not the wait for the last step."""
        self.compute.synchronize()
        self.copy.synchronize()                    # a record upload / W kernel still queued is not this transfer's time (LT1)
        name = self._names[kind]
        before = self._overloads(name)
        e0, e1 = self.cuda.event(timing=True), self.cuda.event(timing=True)
        t0 = time.perf_counter()
        e0.record()
        e0.synchronize()                           # the start stamp is taken now, not when the driver flushes its queue (WDDM batching)
        call()
        e1.record()
        e1.synchronize()                           # stamped now: an unflushed event is stamped when the next work reaches the GPU
        t1 = time.perf_counter()
        self._record_launch(name, n, e0, e1, t0, self._overloads(name) != before, t1)

    # ------------------------------------------------------------------------------------------------------ SoA transfers
    def h2d(self, soa, point: str, slots=None, columns=None) -> None:
        """H2D of host-mirror columns (HD2 (i)-(iv)), counted by ``point`` (HD4)."""
        cols = DEVICE_COLUMNS if columns is None else tuple(columns)
        n = int(self.plan.capacity) if slots is None else int(len(slots))
        if n == 0:
            return
        arg_cols = None if columns is None else list(cols)

        if slots is None:
            self.ci.soa_to_device(self.dsoa, soa, None, arg_cols)
        else:
            for part in _transfer_chunks(slots):               # one timed launch per chunk (LT1: a 2 M-slot subset is not one launch)
                self._timed_transfer("scatter", int(len(part)), lambda part=part: self.ci.soa_to_device(self.dsoa, soa, part, arg_cols))
        self._count(f"h2d:{point}", n * sum(COLUMN_BYTES[c] for c in cols))
        if columns is None and self.bio_launch is not None:     # whole slots: their biology columns too
            from parcels.gpu.cuda.bio import interfaces as gbi

            self.compute.synchronize()
            gbi.biology_to_device(self.bio_launch.biology, self.bsoa, slots)
            self._count(f"h2d:{point}", n * _BIOLOGY_BYTES_SUM, 0)

    def count_launch_list(self) -> None:
        """The launch list was rebuilt and uploaded by the last ``h2d`` (its membership changed, DS3): counted (HD4)."""
        n = int(self.dsoa.n_list)
        if n > 0:
            self._count("h2d:launch_list", 4 * n)

    def d2h(self, soa, point: str, slots=None, columns=None) -> None:
        """D2H of device columns into the host mirror (HD2 (iv)-(vi), RD1); the compute stream is synchronised first."""
        cols = DEVICE_COLUMNS if columns is None else tuple(columns)
        n = int(self.plan.capacity) if slots is None else int(len(slots))
        if n == 0:
            return
        arg_cols = None if columns is None else list(cols)

        if slots is None:
            self.ci.soa_to_host(self.dsoa, soa, None, arg_cols)
        else:
            for part in _transfer_chunks(slots):
                self._timed_transfer("gather", int(len(part)), lambda part=part: self.ci.soa_to_host(self.dsoa, soa, part, arg_cols))
        self._count(f"d2h:{point}", n * sum(COLUMN_BYTES[c] for c in cols))
        if columns is None and self.bio_launch is not None:     # whole slots: their biology columns too (HD2 (vi))
            from parcels.gpu.cuda.bio import interfaces as gbi

            self.compute.synchronize()
            gbi.biology_to_host(self.bio_launch.biology, self.bsoa, slots)
            self._count(f"d2h:{point}", n * _BIOLOGY_BYTES_SUM, 0)
            if slots is None:
                self._bio_stale = False
        self._resolve_launches(False)

    def refresh_biology(self) -> None:
        """Bring the host biology columns up to date for an accessor (BS3); nothing to do after a full download."""
        if not self._bio_stale:
            return
        from parcels.gpu.cuda.bio import interfaces as gbi

        self.check_thread()
        self.compute.synchronize()
        gbi.biology_to_host(self.bio_launch.biology, self.bsoa)
        self._count("d2h:state", int(self.plan.capacity) * _BIOLOGY_BYTES_SUM)
        self._bio_stale = False

    def take_nan_count(self) -> int:
        """The failure-state larva-steps since the last call (TS4; synchronises the device)."""
        self.compute.synchronize()
        return self.bio_launch.take_nan_count()

    def upload_setup(self, soa) -> None:
        """HD2 (i): H2D of every column of every slot of the host mirror."""
        self._step_i = -1
        self.h2d(soa, "setup")
        self.count_launch_list()

    # ---------------------------------------------------------------------------------------------------------- prefetcher
    def begin_execute(self) -> None:
        """Start (or keep) the set's reader thread (RT4, D-220: ONE long-lived thread per set, started at the set's first execute call
        and reused by every later call; it waits idle on its request queue between calls). A stop asked for by
        ``ensure_reader_threads_stopped()`` (RL3) and not yet taken is cancelled; a thread that has already left (asked to by that
        check) is replaced by a new one, so no read is lost. Refuses (RL5) while a reader thread of the process is stuck."""
        _refuse_if_stuck()
        self.check_thread()
        if self._thread is not None:
            with self._state.lock:
                if not self._state.exited:
                    self._state.stop = False                                   # cancel a stop asked for by the check
                    return
        self._state = _ReaderState()
        self._req_q = queue.Queue()
        kz_read = None
        if self.kz_slots:
            kz_read = _kz_reader(self.config.biology, self.bio_launch.constants, self.mesh)
        thread = threading.Thread(target=_reader_loop, name=READER_THREAD, daemon=True,
                                  args=(self._state, self._req_q, self._res_q, self.ds, self.mesh, self.config, self.bufs,
                                        kz_read))
        thread.start()
        self._thread = thread
        self._reader_box["entry"] = _register_reader(thread, self._state, self._req_q, self._set_no)

    def end_execute(self) -> None:
        """End of an execute call (RT4, D-220): the long-lived reader thread stays, idle on its queue (a read in flight stays valid for
        the next call). It is stopped and joined only by the set's finalizer (RL2), the check (RL3) or the exit handler (RL6)."""
        return None

    def _slot_of(self, record: int):
        for i, s in enumerate(self.slots):
            if s.record == record:
                return i
        return None

    def _free_done_buffers(self) -> None:
        for i, st in enumerate(self.buf_state):
            if isinstance(st, tuple) and st[1].query():
                self.buf_state[i] = "free"

    def _get_result(self):
        while True:
            try:
                return self._res_q.get(timeout=0.5)
            except queue.Empty:
                if self._thread is None or not self._thread.is_alive():
                    raise RuntimeError("KELP prefetch: the reader thread is not running while a record is awaited") from None

    def _free_buffer(self, block: bool, needed):
        """Index of a free staging buffer, or None (non-blocking); blocking: progress the pipeline until one frees."""
        while True:
            self._free_done_buffers()
            for i, st in enumerate(self.buf_state):
                if st == "free":
                    return i
            if not block:
                return None
            if "reading" in self.buf_state:
                self._accept(*self._get_result(), needed)
            else:
                for st in self.buf_state:
                    if isinstance(st, tuple):
                        st[1].synchronize()
                        break

    def _request(self, record: int, bi: int) -> None:
        self.buf_state[bi] = "reading"
        self._outstanding[record] = bi
        self._req_q.put((record, bi))

    def _choose_slot(self, needed, protect) -> int:
        best, best_key = None, None
        for i, s in enumerate(self.slots):
            if s.record in needed:
                continue
            key = (0 if s.record < 0 else (1 if s.record not in protect else 2), self.last_used[i])
            if best_key is None or key < best_key:
                best, best_key = i, key
        if best is None:
            raise RuntimeError(f"KELP prefetch: no ring slot is free (depth {len(self.slots)}, needed records {sorted(needed)})")
        return best

    def _accept(self, record: int, bi: int, exc, kz_info, needed) -> None:
        """A read finished: re-raise its error (RT4 (iv)) or upload the record into a ring slot on the copy stream (RT5)."""
        if exc is not None:
            self.buf_state[bi] = "free"
            self._outstanding.pop(record, None)
            raise RuntimeError(f"KELP prefetch: reading record {record} failed on the reader thread {READER_THREAD} "
                               f"({type(exc).__name__}: {exc}; MERGE_SPEC v1.50 RT4)") from exc
        self._outstanding.pop(record, None)
        i = self._choose_slot(set(needed), set(self._la))
        slot = self.slots[i]
        buf = self.bufs[bi]
        name = self._names["w"]
        before = self._w_overloads()
        e0, e1 = self.cuda.event(timing=True), self.cuda.event(timing=True)
        t0 = time.perf_counter()
        e0.record(self.copy)
        if "temp" in buf:                    # before load_record on the same stream: its ready and copy events cover it
            slot.released.wait(self.copy)
            slot.temp.copy_to_device(buf["temp"], stream=self.copy)
        if self.kz_slots:                    # KZ7: uploaded like temp, into the Kz slot of the same ring index
            from parcels.gpu.cuda.bio import interfaces as gbi

            gbi.load_kz_record(self.kz_slots[i], SimpleNamespace(record=record, kz=buf["kz"], kz_nsub=buf["kz_nsub"]),
                               self.copy)
            self._kz_info[i] = kz_info
        done = self.ci.load_record(slot, record, buf["u"], buf["v"], self.step_mesh, self.config.w_source, self.config.w_surface,
                                   self.copy, w_file_up=buf.get("w_file"), w_staging=self.w_staging)
        e1.record(self.copy)
        t1 = time.perf_counter()
        self.buf_state[bi] = ("up", done)
        self.last_used[i] = self._step_i
        self.loads.append(int(record))
        self.build_counts[int(record)] = self.build_counts.get(int(record), 0) + 1
        self._count("h2d:record", self.record_host_bytes)
        ny, nx = self.shape[1], self.shape[2]
        self._record_launch(name, ny * nx, e0, e1, t0, self._w_overloads() != before, t1)

    def _poll(self, needed) -> None:
        """RT5: at a step boundary take every finished read (non-blocking) and recycle the staging buffers whose upload is done."""
        while True:
            try:
                item = self._res_q.get_nowait()
            except queue.Empty:
                break
            self._accept(*item, needed)
        self._free_done_buffers()

    def _scan_next(self, step_i: int, current) -> tuple:
        """RT3: the records that enter the bracket at its next change, found with the CPU's own ``resolve_time_bracket`` for the
        step times t + n dt (cycle wraps as the CPU does; stop has none past the last record)."""
        from parcels.kelp.run import interfaces as ri

        ft = self.file_times
        direction = 1 if self.dt > 0 else -1
        span = float(ft[-1] - ft[0]) + (float(ft[-1] - ft[-2]) if ft.shape[0] > 1 else 1.0)
        for n in range(1, int(span / abs(self.dt)) + 4):
            t = self.t_run_start + (step_i + n) * self.dt
            br = ri.resolve_time_bracket(t, ft, self.on_exhausted, direction)
            if br is None:
                return ()
            recs = (br.idx_a,) if br.idx_a == br.idx_b else (br.idx_a, br.idx_b)
            if set(recs) != set(current):
                return tuple(int(r) for r in recs if r not in current)
        return ()

    def prepare_step(self, step_i: int, idx_a: int, idx_b: int):
        """RT2, RT3, RT5, RT6 at the start of a step: both bracket records resident (waiting for the reader if one is late or
        cold), the lookahead requested. Returns (slot_a, slot_b); appends this step's host wait to ``wait_s`` (HD4)."""
        self._step_i = step_i
        needed = (idx_a,) if idx_a == idx_b else (idx_a, idx_b)
        nset = set(needed)
        wait = 0.0
        t0 = time.perf_counter()
        self._poll(nset)
        wait += time.perf_counter() - t0
        todo = [r for r in needed if self._slot_of(r) is None]
        late = [r for r in todo if r in self._outstanding]
        t0 = time.perf_counter()
        for r in todo:
            if r not in self._outstanding:                                     # a cold load: setup, a resume, a jump (RT6)
                self.cold += 1
                self._request(r, self._free_buffer(True, nset))
        for r in todo:
            while self._slot_of(r) is None:
                self._accept(*self._get_result(), nset)
            self.slots[self._slot_of(r)].ready.synchronize()
        spent = time.perf_counter() - t0
        wait += spent
        if late:
            self.late_count += 1
            self.late_total_s += spent
            self.late_max_s = max(self.late_max_s, spent)
        self.wait_s.append(float(wait))
        found = [self._slot_of(r) for r in needed]
        if any(i is None for i in found):
            self.missing += 1
            raise RuntimeError(f"KELP prefetch: a bracket record of step {step_i} is absent after the wait (records "
                               f"{list(needed)}; MERGE_SPEC v1.50 RT2)")
        for i in found:
            self.last_used[i] = step_i
            info = self._kz_info.pop(i, None)
            if info is not None:
                self._kz_counted.append(info)
        key = (idx_a, idx_b)
        if key != self._la_key:
            self._la = self._scan_next(step_i, nset)
            self._la_key = key
        if not self._outstanding:                                              # RT2: one record in flight
            for r in self._la:
                if self._slot_of(r) is None:
                    bi = self._free_buffer(False, nset)
                    if bi is not None:
                        self._request(r, bi)
                    break
        return self.slots[found[0]], self.slots[found[-1]]

    def take_kz_counts(self) -> list:
        """(counts, n_capped) of the Kz records first used since the last call (empty without a Kz ring)."""
        out, self._kz_counted = self._kz_counted, []
        return out

    # ------------------------------------------------------------------------------------------------------------- launch
    def launch_step(self, step_i: int, slot_a, slot_b, scalars, bio_hook=None) -> None:
        """One RK4 step of the listed slots on the compute stream (DM4); asynchronous, nothing is downloaded (HD2)."""
        self._step_i = step_i
        n_list = int(self.dsoa.n_list)
        if n_list == 0:
            return
        if bio_hook is not None and self.kz_slots:              # the Kz slots of the bracket's ring indices (KZ7)
            bio_hook.kz_a = self.kz_slots[self._slot_of(slot_a.record)]
            bio_hook.kz_b = self.kz_slots[self._slot_of(slot_b.record)]
        name = self._names["step"]
        before = self._overloads(name)
        timings: list = []
        t0 = time.perf_counter()
        if bio_hook is None:
            self.ci.device_step(self.dsoa, self.step_mesh, slot_a, slot_b, scalars, stream=self.compute, timings=timings)
        else:
            self._bio_stale = True
            self.ci.device_step(self.dsoa, self.step_mesh, slot_a, slot_b, scalars, stream=self.compute, timings=timings,
                                bio_hook=bio_hook)
        t1 = time.perf_counter()
        compiled = self._overloads(name) != before
        for k, (e0, e1) in enumerate(timings):
            n = min(MAX_CHUNK, n_list - k * MAX_CHUNK)
            if n > 0:
                self._record_launch(name, n, e0, e1, t0, compiled, t1)

    # ----------------------------------------------------------------------------------------------------------- reports
    def prefetch_stats(self) -> PrefetchStats:
        return PrefetchStats(pinned=bool(self.pinned), cold=int(self.cold), late_count=int(self.late_count),
                             late_total_s=float(self.late_total_s), late_max_s=float(self.late_max_s), missing=int(self.missing),
                             wait_s=tuple(self.wait_s),
                             transfers={k: (int(v[0]), int(v[1])) for k, v in self._transfers.items()},
                             loads=tuple(self.loads))

    def launch_stats(self) -> LaunchStats:
        self._resolve_launches(True)
        rows = tuple((e[0], e[1], e[2], float(e[7]), float(e[8]), e[6]) for e in self._launches)
        return LaunchStats(launches=rows, jit_s=dict(self._jit))
