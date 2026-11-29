"""KELP device choice, device-memory plan, prefetch / launch statistics and the season capacity helper
(implementation of ``parcels.gpu.device.interfaces``; MERGE_SPEC v1.47 DM5, DM6, v1.49 DS7, v1.50 RT4, v1.51 AS1-AS3,
v1.53 CX1, v1.62 BH6, BH7, v1.63 CS1-CS3, v1.64 PB5).

This module is host-only: it imports neither ``numba.cuda`` nor ``parcels.gpu.cuda`` at module level (CX1), and it does not
import its own interfaces module (DM6). The device name and total memory of a non-dry plan are read lazily, inside
``plan_device_memory``, only when the run path passes ``device_free``.

Names whose behaviour needs the GPU run path (the accessors on a GPU set) raise ``NotImplementedError`` naming P4-I1b: this
build (P4-I1a) has no GPU branch of the run path, so no set has device "cuda".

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
from dataclasses import dataclass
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
                       device_free: int | None = None, tracers: Sequence[str] = ()) -> DeviceMemoryPlan:
    """Plan the device memory of a GPU set without allocating (MERGE_SPEC v1.51 AS1-AS3, v1.49 DS7, v1.62 BH6, BH7)."""
    from parcels.gpu import interfaces as gi

    tracers = tuple(tracers)
    if len(set(tracers)) != len(tracers) or any(t not in _TRACER_NAMES for t in tracers):
        raise ValueError(f"plan_device_memory: tracers must be distinct names from {_TRACER_NAMES}, got {tracers!r} "
                         f"(MERGE_SPEC v1.62 BH6)")
    capacity, source = _plan_capacity(capacity_request)
    K, ny, nx = (int(a) for a in record_shape)

    table = dict(SLOT_BYTE_TABLE)                                   # read at every call (v1.49 DS7)
    reserved = dict(SLOT_RESERVATIONS)                              # read at every call (v1.62 BH7)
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


def _require_gpu_set(pset, what: str):
    run = vars(pset).get("_kelp")
    if run is None or getattr(run, "device", "cpu") != "cuda":
        raise ValueError(f"{what}: this ParticleSet has not run on the KELP path with device 'cuda' (the set's device is "
                         f"{'unknown: it has not run on the KELP path' if run is None else getattr(run, 'device', 'cpu')!r})")
    raise NotImplementedError(f"{what} on a GPU set needs the GPU run path (task P4-I1b)")


def kelp_device_plan(pset) -> DeviceMemoryPlan:
    """The plan a GPU set was set up with (AS3). ValueError if the set has not run on the KELP path with device "cuda"."""
    return _require_gpu_set(pset, "kelp_device_plan")


def kelp_device_memory(pset):
    """The allocation ledger at the call, for a set that ran on the GPU path (AS4, AS5). ValueError on a CPU set."""
    return _require_gpu_set(pset, "kelp_device_memory")


def kelp_prefetch_stats(pset) -> PrefetchStats:
    """A copy of the GPU set's PrefetchStats (RT4-RT6, HD2, HD4). ValueError on a CPU set."""
    return _require_gpu_set(pset, "kelp_prefetch_stats")


def kelp_launch_stats(pset) -> LaunchStats:
    """A copy of the GPU set's LaunchStats (LT1, PB5). ValueError on a CPU set."""
    return _require_gpu_set(pset, "kelp_launch_stats")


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
    return None
