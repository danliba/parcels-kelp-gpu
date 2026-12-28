"""Slots and releases, output names and the record-build accessor of the KELP path (contract v1 Phase 3 rows, part A and B;
MERGE_SPEC v1.33 SL2-SL5, v1.35 R30, v1.36, v1.39 O3, O7, O8, v1.41 AU4, v1.42).

Implementation module ``parcels.kelp.io._io`` bound into ``parcels.kelp.io.interfaces`` (MERGE_SPEC v1.8, v1.27, v1.36). It
defines every contract name itself and never imports ``parcels.kelp.io.interfaces`` or the ``kelp`` package (v1.18 PK3).
Module-level imports are NumPy and the standard library only: ``parcels.kelp.run`` (whose ``_run`` module calls into this one
lazily) is imported inside the functions that need it.

The checkpoint functions (``write_checkpoint``, ``read_checkpoint``, ``resume_from_checkpoint``) are MERGE_SPEC v1.34
CK1-CK11 (P3-B2b).
"""
from __future__ import annotations

import datetime
import functools
import hashlib
import json
import math
import os
import tempfile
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
CHECKPOINT_BIOLOGY_PREFIX: str = "bio__"
#: The biology checkpoint members' columns and dtypes (MERGE_SPEC v1.83 BS3, BS12).
_BIOLOGY_DTYPES = {"bio_stage": np.int8, "bio_cause": np.int8, "bio_age_steps": np.int32, "bio_stage_steps": np.int32,
                   "bio_length": np.float64, "bio_out_steps": np.uint16, "bio_temperature": np.float32}
OUTPUT_METADATA_KEYS: tuple[str, ...] = (
    "parcels_fork_commit", "kelp_output_version", "kelp_mesh_path", "kelp_mesh_source", "kelp_w_source",
    "kelp_w_surface", "kelp_w_file", "kelp_on_exhausted", "kelp_dt_s", "kelp_t_run_start_s", "kelp_device",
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
    biology: Mapping[str, np.ndarray] | None = None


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
    queued = run.is_queued(ids) & ~has                                      # SB2 (2): the per-particle queue flag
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
        "kelp_device": str(run.device),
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
_SOA_FIELDS: tuple[str, ...] = ("particle_id", "lon", "lat", "z", "t_release", "kelp_status", "failure_reason", "slot_state",
                                "elem", "state")
_SOA_DTYPES = {"particle_id": np.int64, "lon": np.float64, "lat": np.float64, "z": np.float64, "t_release": np.float64,
               "kelp_status": np.int8, "failure_reason": np.int8, "slot_state": np.uint8, "elem": np.int32, "state": np.int32}
_QUEUE_FIELDS: tuple[str, ...] = ("particle_id", "lon", "lat", "z", "t_release")
_QUEUE_DTYPES = {"particle_id": np.int64, "lon": np.float64, "lat": np.float64, "z": np.float64, "t_release": np.float64}
_POS_KEYS: tuple[str, ...] = ("x", "y", "z")


def _build_provenance(device: str) -> dict:
    """The checkpoint meta key ``build`` (MERGE_SPEC v1.54 RD3). Versions come from package metadata (no numba.cuda import)."""
    from importlib import metadata

    def version(name):
        try:
            return metadata.version(name)
        except metadata.PackageNotFoundError:
            return None

    out = {"device": str(device), "numba": version("numba"), "numba_cuda": version("numba-cuda"), "gpu_name": None,
           "driver": None, "cuda_runtime": None}
    if device == "cuda":                              # a GPU set: the context exists already (K3), so numba.cuda is in use
        from numba import cuda
        from parcels.gpu.cuda._context import ensure_live_context

        ensure_live_context()                         # D-134
        name = cuda.get_current_device().name
        out["gpu_name"] = name.decode() if isinstance(name, bytes) else str(name)
        try:
            out["driver"] = ".".join(str(a) for a in cuda.driver.driver.get_version())
        except Exception:                                                                       # noqa: BLE001
            pass
        try:
            out["cuda_runtime"] = ".".join(str(a) for a in cuda.runtime.get_version())
        except Exception:                                                                       # noqa: BLE001
            pass
        try:                                          # the NVIDIA driver release, where nvidia-smi exists (else the API version)
            smi = subprocess.run(["nvidia-smi", "--query-gpu=driver_version", "--format=csv,noheader"], capture_output=True,
                                 text=True, timeout=30)
            if smi.returncode == 0 and smi.stdout.strip():
                out["driver"] = smi.stdout.strip().splitlines()[0].strip()
        except Exception:                                                                       # noqa: BLE001
            pass
    return out


def _sha256_of(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def forcing_paths(ds, config) -> list[str]:
    """The forcing files a run reads, in the run's order (MERGE_SPEC v1.77 AC12): the recorded ``encoding["source"]`` of the
    fieldset variables U, V, T, S, W that carry one, then ``config.w_file`` (FILE source: the file ``read_tsw`` reads), then,
    with ``[biology]``, its ``temperature_file`` (AC12 (v), D-296 M3) and, with ``kz_source = "file"``, its ``kz_file``
    (D-298 Q3), each realpath once, at its first occurrence. A variable
    whose source was dropped (for example by ``DataArray.fillna``) is not listed: the path of an in-memory array cannot be
    recovered."""
    out: list[str] = []
    for name in ("U", "V", "T", "S", "W"):
        try:
            src = ds[name].encoding.get("source")
        except Exception:                                                                      # noqa: BLE001
            continue
        if isinstance(src, str) and src:
            out.append(src)
    if getattr(config, "w_file", None) is not None:
        out.append(str(config.w_file))
    biology = getattr(config, "biology", None)
    if biology is not None:                                                                    # AC12 (v): last, after w_file
        out.append(str(biology.temperature_file))
        if biology.kz_source == "file":                                                        # AC12 (v) "Kz file" (D-298 Q3)
            out.append(str(biology.kz_file))
    seen, uniq = set(), []
    for p in out:
        real = os.path.realpath(p)
        if real not in seen:
            seen.add(real)
            uniq.append(real)
    return uniq


def warn_unsourced_forcing(ds, config) -> None:
    """Write-time WARNING (MERGE_SPEC v1.77 AC12 (iv), D-183): one per forcing field U, V, T, S, W the fieldset dataset holds
    that has no source file in its encoding, in that order, on the ``parcels`` logger (``config`` is unused; kept for symmetry)."""
    from parcels._logger import logger

    for name in ("U", "V", "T", "S", "W"):
        try:
            var = ds[name]
        except Exception:                                                                      # noqa: BLE001
            continue
        src = var.encoding.get("source")
        if isinstance(src, str) and src:
            continue
        logger.warning(f"KELP checkpoint: no forcing identity for field {name} (no source file in its encoding); a resume "
                       f"cannot check this field's file")


def forcing_identity_meta(ds, config) -> list[dict] | None:
    """The checkpoint meta key ``forcing`` (CK9, AC12): [{path, size, sha256}] in the run's order, or None when no forcing file
    path is recorded on the fieldset."""
    from parcels.gpu.stream import _stream

    paths = forcing_paths(ds, config)
    if not paths:
        return None
    return [{"path": f.path, "size": int(f.size), "sha256": f.sha256} for f in _stream.forcing_file_identity(paths)]


def check_forcing_identity(ck_meta: Mapping, ds, config) -> None:
    """CK11 forcing checks (AC12, D-165), after the file-time checks: (i) no saved key -> WARNING; (ii) lists of other length ->
    ValueError naming ``forcing`` and both lengths; (iii) per file in order, size and sha256 only (the path is not compared)."""
    from parcels._logger import logger
    from parcels.gpu.stream import _stream

    if "forcing" not in ck_meta:
        logger.warning("no forcing identity in checkpoint (a Phase 3 / 4 file); the forcing files are not checked "
                       "(MERGE_SPEC v1.77 AC12)")
        return
    saved = list(ck_meta["forcing"])
    now = _stream.forcing_file_identity(forcing_paths(ds, config))
    if len(saved) != len(now):
        raise ValueError(f"forcing: the checkpoint lists {len(saved)} forcing files, the resuming fieldset has {len(now)} "
                         f"(MERGE_SPEC v1.77 AC12)")
    for s, n in zip(saved, now):
        bad = [k for k, a, b in (("size", int(s["size"]), int(n.size)), ("sha256", str(s["sha256"]), n.sha256)) if a != b]
        if bad:
            raise ValueError(f"forcing file {n.path!r} differs from the checkpoint's {s['path']!r} in {' and '.join(bad)} "
                             f"(saved size {s['size']}, sha256 {s['sha256']}; now size {n.size}, sha256 {n.sha256}; "
                             f"MERGE_SPEC v1.77 AC12)")


def write_checkpoint(pset, path: str | PathLike, *, overwrite: bool = False) -> str:
    """Write a checkpoint of a set that has run on the KELP path (MERGE_SPEC v1.34 CK1-CK10). Atomic: a temporary file in the
    target directory, flushed and fsync'ed, then ``os.replace``d onto the path."""
    import parcels

    run = vars(pset).get("_kelp")
    if run is None:
        raise ValueError("write_checkpoint: this ParticleSet has not run on the KELP path (a set that never ran is its own "
                         "restart; MERGE_SPEC v1.34 CK1)")
    target = os.fspath(path)
    if not str(target).endswith(".npz"):
        raise ValueError(f"write_checkpoint: the checkpoint path {target!r} must have the suffix '.npz' (MERGE_SPEC v1.34 CK10)")
    if os.path.exists(target) and not overwrite:
        raise ValueError(f"write_checkpoint: {target!r} exists (pass overwrite=True to replace it atomically; MERGE_SPEC "
                         f"v1.34 CK10)")
    data = pset._data
    for name, arr in data.items():
        if np.asarray(arr).dtype.kind == "O":
            raise ValueError(f"write_checkpoint: particle variable {name!r} has object dtype, which a checkpoint cannot hold "
                             f"(MERGE_SPEC v1.34 CK6)")
    pos64 = vars(pset).get("_pos64")
    if pos64 is None or any(k not in pos64 for k in _POS_KEYS):
        raise ValueError("write_checkpoint: the set has no float64 release positions (_pos64, MERGE_SPEC v1.24 K8)")

    if run.gpu is not None:                           # RD1 (HD2 (v)): D2H of every column of every slot into the host mirror first
        run.gpu.d2h(run.soa, "checkpoint")
    clock = kelp_run_clock(pset)
    q = kelp_release_queue(pset)
    soa = run.soa
    cfg = run.config
    mesh_path = str(cfg.mesh_path)
    ds = run.ds

    def source_of(name):
        try:
            src = ds[name].encoding.get("source")
        except Exception:                                                                      # noqa: BLE001
            return None
        return None if src is None else str(src)

    members: dict[str, np.ndarray] = {
        "clock_f8": np.array([clock.t_run_start, clock.dt, clock.t], dtype=np.float64),
        "clock_i8": np.array([clock.step_next, clock.next_id, clock.capacity, clock.lookahead_steps], dtype=np.int64),
        "file_times": np.array(run.file_times, dtype=np.float64),
    }
    for f in _SOA_FIELDS:
        members[f"soa__{f}"] = np.array(getattr(soa, f), copy=True)
    for f in _QUEUE_FIELDS:
        members[f"queue__{f}"] = np.array(getattr(q, f), copy=True)
    for name, arr in data.items():
        members[f"pdata__{name}"] = np.array(arr, copy=True)
    for k in _POS_KEYS:
        members[f"pos64__{k}"] = np.array(pos64[k], dtype=np.float64, copy=True)
    if run.bio is not None:                           # BS12: every slot, bytes as held (downloaded above on the GPU)
        for f in _BIOLOGY_DTYPES:
            members[f"{CHECKPOINT_BIOLOGY_PREFIX}{f}"] = np.array(getattr(run.bio.bsoa, f), copy=True)
    config_meta = {"mesh_path": mesh_path, "w_source": str(cfg.w_source.value), "w_surface": str(cfg.w_surface.value),
                   "w_file": None if cfg.w_file is None else str(cfg.w_file), "on_exhausted": str(cfg.on_exhausted)}
    if getattr(cfg, "lifetime_s", None) is not None:                 # BL7 / CK7: the key only when the built-in lifetime is set
        config_meta["lifetime_s"] = float(cfg.lifetime_s)
    if cfg.biology is not None:                                      # CK7 / BS12: the resolved [biology] table
        from parcels.gpu.bio import interfaces as bi

        config_meta["biology"] = json.loads(bi.biology_settings_json(cfg.biology))
    meta = {
        "format": CHECKPOINT_FORMAT,
        "version": CHECKPOINT_VERSION,
        "created_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ"),
        "parcels_version": parcels.__version__,
        "parcels_fork_commit": parcels_fork_commit(),
        "config": config_meta,
        "build": _build_provenance(run.device),
        "mesh_source": str(run.mesh_source),
        "mesh_sha256": _sha256_of(mesh_path),
        "mesh_size": int(os.path.getsize(mesh_path)),
        "fieldset_sources": {"U": source_of("U"), "V": source_of("V")},
        "pclass_variables": [[v.name, np.dtype(v.dtype).str, v.to_write] for v in pset._pclass.variables],
        "members": ["meta", *members],
    }
    warn_unsourced_forcing(ds, cfg)
    forcing = forcing_identity_meta(ds, cfg)
    if forcing is not None:
        meta["forcing"] = forcing
    members_out = {"meta": np.array(json.dumps(meta)), **members}

    directory = os.path.dirname(os.path.abspath(target))
    fd, tmp = tempfile.mkstemp(prefix=".kelp-checkpoint-", suffix=".tmp", dir=directory)
    try:
        with os.fdopen(fd, "wb") as fh:
            np.savez(fh, **members_out)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, target)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    return target


def _member(z, name: str, dtype=None, ndim: int | None = None, length: int | None = None) -> np.ndarray:
    if name not in z.files:
        raise ValueError(f"read_checkpoint: member {name!r} is missing (MERGE_SPEC v1.34 CK10)")
    arr = z[name]
    if dtype is not None and arr.dtype != np.dtype(dtype):
        raise ValueError(f"read_checkpoint: member {name!r} has dtype {arr.dtype}, expected {np.dtype(dtype)} (MERGE_SPEC v1.34 CK10)")
    if ndim is not None and arr.ndim != ndim:
        raise ValueError(f"read_checkpoint: member {name!r} has {arr.ndim} dimension(s), expected {ndim}")
    if length is not None and (arr.ndim < 1 or arr.shape[0] != length):
        raise ValueError(f"read_checkpoint: member {name!r} has length {arr.shape[0] if arr.ndim else None}, expected {length}")
    return arr


def read_checkpoint(path: str | PathLike) -> KelpCheckpoint:
    """Read and check a checkpoint file (MERGE_SPEC v1.34 CK9, CK10, CK11 (1)). ValueError naming what is wrong."""
    from parcels.kelp.run._run import KelpParticleSoA

    p = os.fspath(path)
    if not os.path.exists(p):
        raise ValueError(f"read_checkpoint: {p!r} does not exist")
    try:
        z = np.load(p, allow_pickle=False)
    except Exception as exc:                                                                   # noqa: BLE001
        raise ValueError(f"read_checkpoint: {p!r} is not a readable checkpoint (.npz) file: {type(exc).__name__}: {exc}") from exc
    with z:
        if "meta" not in z.files:
            raise ValueError("read_checkpoint: member 'meta' is missing (MERGE_SPEC v1.34 CK10)")
        raw = z["meta"]
        if raw.shape != () or raw.dtype.kind != "U":
            raise ValueError("read_checkpoint: member 'meta' must be a 0-d unicode array")
        try:
            meta = json.loads(str(raw))
        except ValueError as exc:
            raise ValueError(f"read_checkpoint: member 'meta' is not valid JSON: {exc}") from exc
        if not isinstance(meta, dict) or meta.get("format") != CHECKPOINT_FORMAT:
            raise ValueError(f"read_checkpoint: the file format is {meta.get('format') if isinstance(meta, dict) else None!r}, "
                             f"expected {CHECKPOINT_FORMAT!r} (MERGE_SPEC v1.34 CK9)")
        ver = meta.get("version")
        if isinstance(ver, bool) or not isinstance(ver, int) or ver != CHECKPOINT_VERSION:
            raise ValueError(f"read_checkpoint: the checkpoint version is {ver!r}, this reader reads version "
                             f"{CHECKPOINT_VERSION} only (MERGE_SPEC v1.34 CK9)")
        for key in ("config", "mesh_source", "mesh_sha256", "mesh_size", "fieldset_sources", "pclass_variables", "members",
                    "created_utc", "parcels_version", "parcels_fork_commit"):
            if key not in meta:
                raise ValueError(f"read_checkpoint: meta key {key!r} is missing (MERGE_SPEC v1.34 CK7, CK9)")
        for m in meta["members"]:
            if m not in z.files:
                raise ValueError(f"read_checkpoint: member {m!r} listed in meta is missing from the file (MERGE_SPEC v1.34 CK10)")

        f8 = _member(z, "clock_f8", np.float64, 1, 3)
        i8 = _member(z, "clock_i8", np.int64, 1, 4)
        file_times = _member(z, "file_times", np.float64, 1)
        capacity = int(i8[2])
        soa = KelpParticleSoA(**{f: np.array(_member(z, f"soa__{f}", _SOA_DTYPES[f], 1, capacity), copy=True)
                                 for f in _SOA_FIELDS})
        qlen = _member(z, "queue__particle_id", np.int64, 1).shape[0]
        queue = ReleaseQueue(**{f: np.array(_member(z, f"queue__{f}", _QUEUE_DTYPES[f], 1, qlen), copy=True)
                                for f in _QUEUE_FIELDS})
        pnames = [m[len("pdata__"):] for m in meta["members"] if m.startswith("pdata__")]
        pdata = {n: np.array(_member(z, f"pdata__{n}"), copy=True) for n in pnames}
        for n, a in pdata.items():
            if a.dtype.kind == "O" or a.ndim < 1:
                raise ValueError(f"read_checkpoint: member 'pdata__{n}' has an unusable dtype / shape")
        if "particle_id" not in pdata:
            raise ValueError("read_checkpoint: member 'pdata__particle_id' is missing (MERGE_SPEC v1.34 CK6)")
        npart = pdata["particle_id"].shape[0]
        for n, a in pdata.items():
            if a.shape[0] != npart:
                raise ValueError(f"read_checkpoint: member 'pdata__{n}' has length {a.shape[0]}, expected {npart}")
        pos64 = {k: np.array(_member(z, f"pos64__{k}", np.float64, 1, npart), copy=True) for k in _POS_KEYS}
        biology = None
        if "biology" in meta["config"] or any(m.startswith(CHECKPOINT_BIOLOGY_PREFIX) for m in meta["members"]):
            biology = {f: np.array(_member(z, f"{CHECKPOINT_BIOLOGY_PREFIX}{f}", d, 1, capacity), copy=True)
                       for f, d in _BIOLOGY_DTYPES.items()}
        t_run_start, dt, t = (float(x) for x in f8)
        clock = KelpRunClock(t_run_start=t_run_start, dt=dt, t=t, step_next=int(i8[0]), next_id=int(i8[1]),
                             capacity=capacity, lookahead_steps=int(i8[3]))
        return KelpCheckpoint(meta=meta, clock=clock, file_times=np.array(file_times, copy=True), soa=soa, queue=queue,
                              particle_data=pdata, pos64=pos64, biology=biology)


def _check_checkpoint_consistency(ck) -> None:
    """CK11 step (1b) (MERGE_SPEC v1.34, OPEN-57 (a)): the checkpoint is internally consistent; each failure is a ValueError
    naming the item."""
    c = ck.clock
    L = int(math.floor(86400.0 / abs(float(c.dt))))
    if int(c.lookahead_steps) != L:
        raise ValueError(f"resume_from_checkpoint: the checkpoint's lookahead {int(c.lookahead_steps)} differs from "
                         f"floor(86400.0 / abs(dt)) = {L} (dt = {float(c.dt)!r} s; MERGE_SPEC v1.34 CK11 (1b))")
    s = ck.soa
    state = np.asarray(s.slot_state)
    pid = np.asarray(s.particle_id, dtype=np.int64)
    free = state == _FREE
    bad = np.flatnonzero(free != (pid == -1))
    if bad.size:
        j = int(bad[0])
        raise ValueError(f"resume_from_checkpoint: slot_state and particle_id disagree at slot {j} (slot_state {int(state[j])}, "
                         f"particle_id {int(pid[j])}): a slot is FREE iff its particle_id is -1 ({bad.size} slot(s); "
                         f"MERGE_SPEC v1.34 CK11 (1b))")
    slot_ids = pid[~free]
    queue_ids = np.asarray(ck.queue.particle_id, dtype=np.int64)
    both = np.concatenate([slot_ids, queue_ids])
    if np.unique(both).size != both.size:
        vals, counts = np.unique(both, return_counts=True)
        raise ValueError(f"resume_from_checkpoint: particle_id {vals[counts > 1][:5].tolist()} occurs twice among the "
                         f"non-FREE slots and the queue (MERGE_SPEC v1.34 CK11 (1b))")
    data_ids = ck.particle_data.get("particle_id")
    parts = [("the non-FREE slots", slot_ids), ("the queue", queue_ids)]
    if data_ids is not None:
        parts.append(("Parcels' data", np.asarray(data_ids, dtype=np.int64).reshape(-1)))
    for what, ids in parts:
        if ids.size and int(c.next_id) <= int(ids.max()):
            raise ValueError(f"resume_from_checkpoint: next_id {int(c.next_id)} is not greater than the largest particle_id "
                             f"{int(ids.max())} of {what} (MERGE_SPEC v1.34 CK11 (1b))")


def resume_from_checkpoint(fieldset, pclass, path: str | PathLike, *, mesh_path: str | PathLike | None = None):
    """Resume from a checkpoint (MERGE_SPEC v1.34 CK11, OPEN-38 (a)): a new ParticleSet on the KELP path, whose next
    ``execute`` continues at step_next. The environment variables of v1.25 C1 are not read."""
    from parcels._core.particleset import ParticleSet
    from parcels.kelp.run._run import _resumed_run, resolve_run_config

    ck = read_checkpoint(path)                                                                  # (1)
    _check_checkpoint_consistency(ck)                                                           # (1b)
    meta = ck.meta
    saved = [(str(v[0]), np.dtype(v[1]), v[2]) for v in meta["pclass_variables"]]               # (2)
    now = [(v.name, np.dtype(v.dtype), v.to_write) for v in pclass.variables]
    saved_by, now_by = {n: (d, w) for n, d, w in saved}, {n: (d, w) for n, d, w in now}
    for n, _, _ in now:
        if n not in saved_by:
            raise ValueError(f"resume_from_checkpoint: particle class Variable {n!r} is not in the checkpoint's class "
                             f"(MERGE_SPEC v1.34 CK11 (2))")
    for n, _, _ in saved:
        if n not in now_by:
            raise ValueError(f"resume_from_checkpoint: the checkpoint's Variable {n!r} is not in the particle class "
                             f"(MERGE_SPEC v1.34 CK11 (2))")
    for n, d, w in now:
        if saved_by[n] != (d, w):
            raise ValueError(f"resume_from_checkpoint: Variable {n!r} is {d}, to_write={w!r} in the particle class but "
                             f"{saved_by[n][0]}, to_write={saved_by[n][1]!r} in the checkpoint (MERGE_SPEC v1.34 CK11 (2))")
    if [n for n, _, _ in now] != [n for n, _, _ in saved]:
        raise ValueError(f"resume_from_checkpoint: the particle class Variables are in another order "
                         f"({[n for n, _, _ in now]} vs {[n for n, _, _ in saved]}; MERGE_SPEC v1.34 CK11 (2))")

    cfg_meta = meta["config"]                                                                   # (3)
    use_mesh = os.fspath(mesh_path) if mesh_path is not None else str(cfg_meta["mesh_path"])
    if not os.path.isfile(use_mesh):
        raise ValueError(f"resume_from_checkpoint: the mesh file {use_mesh!r} does not exist (MERGE_SPEC v1.34 CK11 (3))")
    if os.path.getsize(use_mesh) != int(meta["mesh_size"]):
        raise ValueError(f"resume_from_checkpoint: the mesh file {use_mesh!r} has size {os.path.getsize(use_mesh)} bytes, the "
                         f"checkpoint recorded mesh_size {int(meta['mesh_size'])}")
    digest = _sha256_of(use_mesh)
    if digest != meta["mesh_sha256"]:
        raise ValueError(f"resume_from_checkpoint: the mesh file {use_mesh!r} has mesh_sha256 {digest}, the checkpoint "
                         f"recorded {meta['mesh_sha256']}")
    config = resolve_run_config({**cfg_meta, "mesh_path": use_mesh})
    run = _resumed_run(fieldset, ck, config, str(meta["mesh_source"]), path)                    # (3), (4)

    ngrids = len(fieldset.gridset)                                                              # (5)
    ei = ck.particle_data.get("ei")
    if ei is None or ei.ndim != 2 or ei.shape[1] != ngrids:
        raise ValueError(f"resume_from_checkpoint: the checkpoint's 'ei' (shape {None if ei is None else ei.shape}) does not "
                         f"match the fieldset's {ngrids} grid(s)")
    pset = ParticleSet(fieldset=fieldset, pclass=pclass)
    pset._data = {n: np.array(a, copy=True) for n, a in ck.particle_data.items()}
    pset._pos64 = {k: np.array(v, copy=True) for k, v in ck.pos64.items()}
    pset._kelp = run
    return pset
