"""Slots and releases, output names and the record-build accessor of the KELP path (contract v1 Phase 3 rows, part A and B;
MERGE_SPEC v1.33 SL2-SL5, v1.35 R30, v1.36, v1.39 O3, O7, O8, v1.41 AU4, v1.42).

Implementation module ``parcels.kelp.io._io`` bound into ``parcels.kelp.io.interfaces`` (MERGE_SPEC v1.8, v1.27, v1.36). It
defines every contract name itself and never imports ``parcels.kelp.io.interfaces`` or the ``kelp`` package (v1.18 PK3).
Module-level imports are NumPy and the standard library only: ``parcels.kelp.run`` (whose ``_run`` module calls into this one
lazily) is imported inside the functions that need it.

The checkpoint functions (``write_checkpoint``, ``read_checkpoint``, ``resume_from_checkpoint``) are P3-B2b: they raise
NotImplementedError here (MERGE_SPEC v1.42, "a not-yet-built function may raise NotImplementedError from _io.py").
"""
from __future__ import annotations

import functools
import os
import subprocess
from collections.abc import Mapping
from dataclasses import dataclass
from os import PathLike

import numpy as np
import numpy.typing as npt

F64 = npt.NDArray[np.float64]
I64 = npt.NDArray[np.int64]
I8 = npt.NDArray[np.int8]

CAPACITY_ENV: str = "PARCELS_KELP_CAPACITY"
RELEASE_LOOKAHEAD_S: float = 86400.0
CHECKPOINT_FORMAT: str = "parcels-kelp-checkpoint"
CHECKPOINT_VERSION: int = 1

OUTPUT_STATUS_COLUMN: str = "kelp_status"
OUTPUT_REASON_COLUMN: str = "failure_reason"
OUTPUT_FORMAT_VERSION: str = "1"
OUTPUT_STATUS_ATTRS: Mapping[str, str] = {
    "long_name": "KELP particle status",
    "flag_values": "1 2 3 4",
    "flag_meanings": "alive beached outside not_released",
}
OUTPUT_REASON_ATTRS: Mapping[str, str] = {
    "long_name": "KELP particle failure reason",
    "flag_values": "0 1 2 3 4",
    "flag_meanings": "none interpolation_failed out_of_bounds surface_hit bottom_hit",
}
OUTPUT_METADATA_KEYS: tuple[str, ...] = (
    "parcels_fork_commit", "kelp_output_version", "kelp_mesh_path", "kelp_mesh_source", "kelp_w_source",
    "kelp_w_surface", "kelp_w_file", "kelp_on_exhausted", "kelp_dt_s", "kelp_t_run_start_s",
)

# SlotState / KelpStatus / FailureReason values (MERGE_SPEC v1.12, v1.13 ST6), as integers
_FREE, _PENDING, _ACTIVE, _RETIRED = 0, 1, 2, 3
_NOT_RELEASED = 4


@dataclass(frozen=True)
class KelpRunClock:
    """Clock, step index, ids and slot bookkeeping of a KELP-path set (MERGE_SPEC v1.34 CK4, CK5; v1.33 SL2, SL5)."""

    t_run_start: float
    dt: float
    t: float
    step_next: int
    next_id: int
    capacity: int
    lookahead_steps: int


@dataclass(frozen=True)
class ReleaseQueue:
    """The particles of a set that have no slot yet (MERGE_SPEC v1.33 SL2), as a snapshot in queue order."""

    particle_id: I64
    lon: F64
    lat: F64
    z: F64
    t_release: F64


@dataclass(frozen=True)
class KelpCheckpoint:
    """The content of one checkpoint file, as read (MERGE_SPEC v1.34 CK2-CK10)."""

    meta: Mapping[str, object]
    clock: KelpRunClock
    file_times: F64
    soa: object
    queue: ReleaseQueue
    particle_data: Mapping[str, np.ndarray]
    pos64: Mapping[str, F64]


# ============================================================================================================ SL5, R30
def resolve_capacity(n_known: int, environ: Mapping[str, str] | None = None) -> int:
    """SoA capacity of a KELP-path set (MERGE_SPEC v1.33 SL5, OPEN-33 (a))."""
    env = os.environ if environ is None else environ
    if CAPACITY_ENV in env:
        value = env[CAPACITY_ENV]
        if not (isinstance(value, str) and value.isascii() and value.isdecimal()) or int(value) < 1:
            raise ValueError(f"{CAPACITY_ENV} = {value!r}: must be a decimal integer >= 1 (the SoA capacity of the KELP "
                             f"path, MERGE_SPEC v1.33 SL5)")
        return int(value)
    if isinstance(n_known, bool) or not isinstance(n_known, (int, np.integer)) or n_known < 1:
        raise ValueError(f"the KELP path needs at least one particle in the set to size the SoA ({CAPACITY_ENV} is unset), "
                         f"got {n_known!r}")
    return int(n_known)


def check_step_grid(file_times: F64, t_run_start: float, dt: float) -> None:
    """The step-grid rule of run setup (MERGE_SPEC v1.35 R30, OPEN-30; v1.24 K3 (5a))."""
    ft = np.asarray(file_times, dtype=np.float64)
    a = abs(float(dt))
    if ft.shape[0] < 2:
        return
    spacing = np.diff(ft)
    bad = [(k, float(spacing[k])) for k in range(spacing.shape[0])
           if not (float(spacing[k]) == float(np.floor(spacing[k]))) or not (float(spacing[k]) % a == 0.0)]
    if bad:
        shown = ", ".join(f"k = {k}: file_times[{k + 1}] - file_times[{k}] = {sp!r} s" for k, sp in bad[:5])
        raise ValueError(f"MERGE_SPEC v1.35 R30: dt = {float(dt)!r} s does not divide the record spacing(s) {shown}"
                         f"{' (and more)' if len(bad) > 5 else ''} (every spacing must be a whole number of seconds and a "
                         f"multiple of abs(dt)); the KELP path refuses the run at setup")
    off = float(t_run_start) - float(ft[0])
    if not (off % a == 0.0):
        raise ValueError(f"MERGE_SPEC v1.35 R30: t_run_start = {float(t_run_start)!r} s is not on the dt = {float(dt)!r} s "
                         f"grid of the first record (t_run_start - file_times[0] = {off!r} s is not a multiple of "
                         f"abs(dt)); the KELP path refuses the run at setup")
    return None


# ================================================================================================================ SL4
def free_retired(soa) -> I64:
    """The lazy free sweep (MERGE_SPEC v1.33 SL4): every RETIRED slot becomes FREE, in place."""
    slots = np.flatnonzero(soa.slot_state == _RETIRED).astype(np.int64)
    if slots.shape[0]:
        soa.particle_id[slots] = -1
        soa.lon[slots] = 0.0
        soa.lat[slots] = 0.0
        soa.z[slots] = 0.0
        soa.t_release[slots] = 0.0
        soa.kelp_status[slots] = 0
        soa.failure_reason[slots] = 0
        soa.slot_state[slots] = _FREE
        soa.elem[slots] = -1
        soa.state[slots] = 0
    return slots


# ========================================================================================================== accessors
def _run_of(pset):
    run = vars(pset).get("_kelp")
    if run is None:
        raise ValueError("this ParticleSet has not run on the KELP path (no KELP run state yet)")
    return run


def kelp_release_queue(pset) -> ReleaseQueue:
    """A snapshot (copies) of the release queue of a set on the KELP path (MERGE_SPEC v1.33 SL2)."""
    run = _run_of(pset)
    q = run.queue
    return ReleaseQueue(particle_id=q["id"].copy(), lon=q["lon"].copy(), lat=q["lat"].copy(), z=q["z"].copy(),
                        t_release=q["t"].copy())


def kelp_run_clock(pset) -> KelpRunClock:
    """The clock and bookkeeping of a set on the KELP path (MERGE_SPEC v1.34 CK4, CK5; v1.33 SL5, SL6)."""
    run = _run_of(pset)
    return KelpRunClock(t_run_start=float(run.t_run_start), dt=float(run.dt), t=float(run.t),
                        step_next=int(round((run.t - run.t_run_start) / run.dt)), next_id=int(run.next_id),
                        capacity=int(run.soa.capacity), lookahead_steps=int(run.lookahead))


def kelp_record_builds(pset) -> Mapping[int, int]:
    """Test accessor (MERGE_SPEC v1.42, v1.41 AU4): {record: number of builds}, keys ascending."""
    run = _run_of(pset)
    return {int(k): int(v) for k, v in sorted(run.build_counts.items())}


# ============================================================================================================== output
def kelp_output_codes(pset, particle_ids: I64) -> tuple[I8, I8]:
    """The (kelp_status, failure_reason) pair a write at the current step boundary gives each particle (MERGE_SPEC v1.39 O3)."""
    run = _run_of(pset)
    ids = np.asarray(particle_ids, dtype=np.int64).reshape(-1)
    soa = run.soa
    status = np.zeros(ids.shape, dtype=np.int8)
    reason = np.zeros(ids.shape, dtype=np.int8)
    slots = run.lookup(ids)
    has = slots >= 0
    live = np.zeros(ids.shape, dtype=bool)
    live[has] = (soa.slot_state[slots[has]] == _PENDING) | (soa.slot_state[slots[has]] == _ACTIVE)
    status[live] = soa.kelp_status[slots[live]]
    reason[live] = soa.failure_reason[slots[live]]
    queued = np.isin(ids, run.queue["id"]) & ~has
    status[queued] = _NOT_RELEASED
    reason[queued] = 0
    unknown = ~(live | queued)
    if unknown.any():
        raise ValueError(f"kelp_output_codes: ids {ids[unknown][:10].tolist()} are not particles of the set (never "
                         f"released, or deleted: RETIRED and FREE slots have no current pair; MERGE_SPEC v1.39 O3)")
    return status, reason


def kelp_output_metadata(pset) -> dict[str, str]:
    """The fork's schema-metadata entries of a KELP-path output file (MERGE_SPEC v1.39 O7 (2))."""
    run = _run_of(pset)
    cfg = run.config
    out = {
        "parcels_fork_commit": parcels_fork_commit(),
        "kelp_output_version": OUTPUT_FORMAT_VERSION,
        "kelp_mesh_path": str(cfg.mesh_path),
        "kelp_mesh_source": str(run.mesh_source),
        "kelp_w_source": str(cfg.w_source.value),
        "kelp_w_surface": str(cfg.w_surface.value),
        "kelp_w_file": "" if cfg.w_file is None else str(cfg.w_file),
        "kelp_on_exhausted": str(cfg.on_exhausted),
        "kelp_dt_s": str(int(run.dt)),
        "kelp_t_run_start_s": repr(float(run.t_run_start)),
    }
    assert tuple(out) == OUTPUT_METADATA_KEYS
    return out


@functools.cache
def parcels_fork_commit() -> str:
    """The fork's git commit for provenance (MERGE_SPEC v1.39 O8, v1.18 PK4)."""
    try:
        import parcels

        checkout = os.path.dirname(os.path.dirname(os.path.realpath(parcels.__file__)))      # .../src
        top = os.path.dirname(checkout)
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}

        def git(*args):
            return subprocess.run(["git", "-C", top, *args], capture_output=True, text=True, timeout=60, env=env)

        inside = git("rev-parse", "--is-inside-work-tree")
        if inside.returncode != 0 or inside.stdout.strip() != "true":
            return "unknown"
        head = git("rev-parse", "HEAD")
        if head.returncode != 0 or len(head.stdout.strip()) != 40:
            return "unknown"
        status = git("status", "--porcelain", "--untracked-files=no", "--", os.path.basename(checkout))
        if status.returncode != 0:
            return "unknown"
        return head.stdout.strip() + ("-dirty" if status.stdout.strip() else "")
    except Exception:                                                                         # noqa: BLE001
        return "unknown"


# ============================================================================================ checkpoint (P3-B2b)
def write_checkpoint(pset, path: str | PathLike, *, overwrite: bool = False) -> str:
    """Checkpoint writer (MERGE_SPEC v1.34): P3-B2b."""
    raise NotImplementedError("write_checkpoint is P3-B2b (checkpoint and restart, MERGE_SPEC v1.34)")


def read_checkpoint(path: str | PathLike) -> KelpCheckpoint:
    """Checkpoint reader (MERGE_SPEC v1.34): P3-B2b."""
    raise NotImplementedError("read_checkpoint is P3-B2b (checkpoint and restart, MERGE_SPEC v1.34)")


def resume_from_checkpoint(fieldset, pclass, path: str | PathLike, *, mesh_path: str | PathLike | None = None):
    """Resume from a checkpoint (MERGE_SPEC v1.34 CK11): P3-B2b."""
    raise NotImplementedError("resume_from_checkpoint is P3-B2b (checkpoint and restart, MERGE_SPEC v1.34)")
