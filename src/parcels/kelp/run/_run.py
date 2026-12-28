# The time-bracket functions of this module (``resolve_time_bracket``, ``velocity_payload``, the blend of the step
# velocity) are reimplemented from KELP (CliDyn/kelp), files kelp/tracking.py (``_resolve_time_bracket``,
# ``_build_vel_payload``) and kelp/core/io.py (``_blend``), as installed in the oracle environment: kelp-tracker 1.1.0,
# git commit e72e3b76f5463d13eb1ee9081c89236b6356ac91. KELP's licence follows.
# Copyright (c) 2026, Ivan Kuznetsov
#
# Redistribution and use in source and binary forms, with or without
# modification, are permitted provided that the following conditions are met:
#
# 1. Redistributions of source code must retain the above copyright notice, this
#    list of conditions and the following disclaimer.
#
# 2. Redistributions in binary form must reproduce the above copyright notice,
#    this list of conditions and the following disclaimer in the documentation
#    and/or other materials provided with the distribution.
#
# 3. Neither the name of the copyright holder nor the names of its
#    contributors may be used to endorse or promote products derived from
#    this software without specific prior written permission.
#
# THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
# AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
# IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
# DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE
# FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
# DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR
# SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER
# CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY,
# OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
# OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
"""KELP run path inside Parcels (contract v1 Phase 2 rows; MERGE_SPEC v1.12, v1.13, v1.16, v1.24-v1.27, v1.30).

Implementation module ``parcels.kelp.run._run`` bound into ``parcels.kelp.run.interfaces`` (MERGE_SPEC v1.8, v1.27).
It defines every contract name itself and never imports ``parcels.kelp.run.interfaces`` or the ``kelp`` package
(v1.18 PK3). The step numerics are reached only through ``parcels.gpu.step.interfaces`` (``build_step_mesh``,
``kelp_rk4_step``, ``RecordVelocity``), the Phase 1 conversion only through ``parcels.kelp.interfaces`` and
``parcels.gpu.interfaces``; all of them are imported lazily, so importing this module (which
``parcels.kernels`` does while ``parcels`` itself is being imported) pulls in NumPy and the standard library only.

Parts: run config (C1-C6), SoA and slot states (ST1-ST8), derived Parcels state (v1.12), time bracket and payload
(v1.16 T2), record forcing and the T/S/W reader (v1.26), the kernel marker and the ``execute`` loop of the KELP path
(K1-K8, v1.30).
"""
from __future__ import annotations

import datetime
import enum
import logging
import math
import os
import tomllib
import warnings
from collections.abc import Mapping
from dataclasses import dataclass
from os import PathLike
from typing import TYPE_CHECKING, Literal

import numpy as np
import numpy.typing as npt

if TYPE_CHECKING:
    from parcels.gpu.bio.interfaces import BiologySettings
    from parcels.gpu.interfaces import WSource, WSurface
    from parcels.gpu.step.interfaces import RecordVelocity
    from parcels.kelp.interfaces import ConvertedMesh

F64 = npt.NDArray[np.float64]
F32 = npt.NDArray[np.float32]
I8 = npt.NDArray[np.int8]
U8 = npt.NDArray[np.uint8]
I32 = npt.NDArray[np.int32]
I64 = npt.NDArray[np.int64]

RUN_CONFIG_ENV: str = "PARCELS_KELP_CONFIG"
MESH_ENV: str = "PARCELS_KELP_MESH"


class KelpStatus(enum.IntEnum):
    """KELP ParticleStatus values (MERGE_SPEC v1.12). Stored int8 (v1.13 ST5)."""

    ALIVE = 1
    BEACHED = 2
    OUTSIDE = 3
    NOT_RELEASED = 4
    DEAD = 5                             # biology runs only (MERGE_SPEC v1.83 BS5)


class FailureReason(enum.IntEnum):
    """KELP FailureReason values (MERGE_SPEC v1.12), sticky. SURFACE_HIT / BOTTOM_HIT reserved, never written."""

    NONE = 0
    INTERPOLATION_FAILED = 1
    OUT_OF_BOUNDS = 2
    SURFACE_HIT = 3
    BOTTOM_HIT = 4


class SlotState(enum.IntEnum):
    """Slot states of the SoA (MERGE_SPEC v1.13 ST6). Stored uint8."""

    FREE = 0
    PENDING = 1
    ACTIVE = 2
    RETIRED = 3


# ======================================================================================================== run config
@dataclass(frozen=True)
class KelpRunConfig:
    """Resolved run config of the KELP path (MERGE_SPEC v1.25); see the interface stub for the field meanings."""

    mesh_path: str
    w_source: WSource
    w_surface: WSurface
    w_file: str | None = None
    on_exhausted: str = "stop"
    lifetime_s: float | None = None
    biology: BiologySettings | None = None


_CONFIG_KEYS = ("mesh_path", "w_source", "w_surface", "w_file", "on_exhausted", "lifetime_s", "parity", "biology")
_LIFETIME_MAX = 2.0 ** 52


def _resolve_lifetime(value) -> float | None:
    """BL1 / C2: absent or None -> None; a finite int / float (not bool) in (0, 2**52] -> float(value); else ValueError."""
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float, np.integer, np.floating)):
        raise ValueError(f"run config key 'lifetime_s': {value!r} is not allowed; expected a number of seconds "
                         f"(int or float, not bool) with 0 < lifetime_s <= 2**52, or the key absent (no built-in lifetime)")
    if isinstance(value, (int, np.integer)):
        ok = 0 < int(value) <= 2 ** 52
    else:
        ok = math.isfinite(float(value)) and 0.0 < float(value) <= _LIFETIME_MAX
    if not ok:
        raise ValueError(f"run config key 'lifetime_s': {value!r} is not allowed; it must be finite with "
                         f"0 < lifetime_s <= 2**52 s (4503599627370496)")
    return float(value)


def _enum_value(key: str, value, enum_cls, allowed: tuple[str, ...]):
    if isinstance(value, enum_cls):
        return value
    if isinstance(value, str):
        for member in enum_cls:
            if member.value == value:
                return member
    raise ValueError(f"run config key {key!r}: {value!r} is not allowed; the allowed values are "
                     f"{', '.join(repr(a) for a in allowed)} (exact lower-case strings or the enum members)")


def resolve_run_config(mapping: Mapping[str, object]) -> KelpRunConfig:
    """Resolve a run-config mapping (MERGE_SPEC v1.25 C2-C5; v1.5 W8; v1.81 WD2). Never reads files.

    Keys: mesh_path, w_source, w_surface, w_file, on_exhausted, lifetime_s and `parity` (v1.81 WD2): a bool (not an int),
    default false; any other value is a ValueError naming `parity`; `parity = true` with a resolved w_surface other than
    "residual" is a ValueError (`parity = true needs w_surface = "residual"`). The key is checked and not stored
    (KelpRunConfig has no field). This function does not refuse w_surface = "residual" (function-level callers, resolver
    tests and a resume are unaffected); the refusal sits in `load_run_config`. Default pair: (CONTINUITY, FIXW).
    """
    from parcels.gpu.interfaces import WSource, WSurface

    if not isinstance(mapping, Mapping):
        raise ValueError(f"run config must be a mapping, got {type(mapping).__name__}")
    unknown = [k for k in mapping if k not in _CONFIG_KEYS]
    if unknown:
        raise ValueError(f"run config: unknown key {unknown[0]!r} (allowed keys: {', '.join(_CONFIG_KEYS)})")
    if "mesh_path" not in mapping or mapping["mesh_path"] is None:
        raise ValueError("run config key 'mesh_path' is required (the derived NEMO mesh file)")
    mp = mapping["mesh_path"]
    if not isinstance(mp, (str, PathLike)):
        raise ValueError(f"run config key 'mesh_path': expected a string or path, got {type(mp).__name__}")
    mesh_path = os.fspath(mp)
    if not isinstance(mesh_path, str) or mesh_path == "":
        raise ValueError("run config key 'mesh_path': must be a non-empty string")

    w_source = _enum_value("w_source", mapping.get("w_source", WSource.CONTINUITY), WSource, ("continuity", "file"))
    w_surface = _enum_value("w_surface", mapping.get("w_surface", WSurface.FIXW), WSurface, ("residual", "fixw"))

    parity = mapping.get("parity", False)
    if not isinstance(parity, bool):
        raise ValueError(f"run config key 'parity': {parity!r} is not allowed; expected a boolean (true or false), "
                         f"or the key absent (false)")
    if parity and w_surface is not WSurface.RESIDUAL:
        raise ValueError('run config key \'parity\': parity = true needs w_surface = "residual" (the flag is only for '
                         'parity runs on uncorrected W, v1.81 PX1)')

    w_file = mapping.get("w_file")
    if w_source is WSource.FILE:
        if w_file is None:
            raise ValueError("run config key 'w_file' is required when w_source is 'file'")
    elif w_file is not None:
        raise ValueError("run config key 'w_file' is refused unless w_source is 'file'")
    if w_file is not None:
        if not isinstance(w_file, (str, PathLike)):
            raise ValueError(f"run config key 'w_file': expected a string or path, got {type(w_file).__name__}")
        w_file = os.fspath(w_file)

    on_exhausted = mapping.get("on_exhausted", "stop")
    if not isinstance(on_exhausted, str) or on_exhausted not in ("stop", "cycle"):
        raise ValueError(f"run config key 'on_exhausted': {on_exhausted!r} is not allowed; the allowed values are "
                         f"'stop' and 'cycle'")
    lifetime_s = _resolve_lifetime(mapping.get("lifetime_s"))
    biology = None
    if "biology" in mapping:                                                  # BC2: the [biology] table
        table = mapping["biology"]
        if not isinstance(table, Mapping):
            raise ValueError(f"run config key 'biology': {table!r} is not allowed; expected a table ([biology])")
        from parcels.gpu.bio import interfaces as bi

        biology = bi.resolve_biology_table(table)
    return KelpRunConfig(mesh_path=mesh_path, w_source=w_source, w_surface=w_surface, w_file=w_file,
                         on_exhausted=on_exhausted, lifetime_s=lifetime_s, biology=biology)


def refuse_biology_on_stock_path(environ: Mapping[str, str] | None = None) -> None:
    """MERGE_SPEC v1.84 BC2 (D-273 M6 Q1), BS14 (7): the stock path's read-only look at the run config.

    ValueError iff PARCELS_KELP_CONFIG is non-empty, names an existing regular file that reads as UTF-8 TOML, and that file
    has a top-level key `biology`. Every other case returns silently; no other key is read. A FIFO or device is never
    opened. Standard library only.
    """
    env = os.environ if environ is None else environ
    path = env.get(RUN_CONFIG_ENV, "")
    if path == "" or not os.path.isfile(path):
        return
    try:
        with open(path, "rb") as fh:
            table = tomllib.loads(fh.read().decode("utf-8"))
    except (OSError, ValueError, RecursionError):      # unreadable, not UTF-8, not TOML (too deeply nested included)
        return
    if "biology" in table:
        raise ValueError(f"{RUN_CONFIG_ENV} = {path!r}: the run config has a `biology` key, and biology exists on the KELP "
                         f"path only; this execute takes the stock path (MERGE_SPEC v1.84 BC2)")


def load_run_config(environ: Mapping[str, str] | None = None) -> KelpRunConfig:
    """Run config of a KELP-path run started from a user script (MERGE_SPEC v1.25 C1, the three cases; v1.81 WD2).

    Case (ii), the TOML file named by PARCELS_KELP_CONFIG, takes the optional boolean key `parity` (default false). A file
    whose resolved w_surface is "residual" (uncorrected W) is refused with ValueError (message E-W1: names residual,
    `parity = true`, v1.81 PX1, class KX, D-248) unless the file sets `parity = true`; an accepted parity config logs
    one WARNING on the `parcels` logger. w_surface = "fixw" is the default; FILE + FIXW stays allowed. Case (i) always
    resolves to (CONTINUITY, FIXW). A resume does not come here (it reads the checkpoint's saved config).
    """
    env = os.environ if environ is None else environ
    if RUN_CONFIG_ENV not in env:                                              # case (i): unset
        if MESH_ENV in env:
            value = env[MESH_ENV]
            if value == "":
                raise ValueError(f"{MESH_ENV} is set but empty (set but empty: unset it, or give the derived mesh "
                                 f"file; the empty string is not the defaults)")
            return resolve_run_config({"mesh_path": value})
        raise ValueError(f"no KELP run config: {RUN_CONFIG_ENV} is unset and the mesh path has no source: set "
                         f"{RUN_CONFIG_ENV} to a TOML file with mesh_path, or set {MESH_ENV} to the derived mesh file")
    value = env[RUN_CONFIG_ENV]
    if value == "":                                                            # case (iii)
        raise ValueError(f"{RUN_CONFIG_ENV} is set but empty (set but empty: a job line "
                         f"'{RUN_CONFIG_ENV}=$CFG' with CFG unset must not run the defaults)")
    path = os.fspath(value)                                                    # case (ii)
    if not os.path.exists(path):
        raise ValueError(f"{RUN_CONFIG_ENV} = {path!r}: the run-config file does not exist")
    try:
        with open(path, "rb") as fh:
            raw = fh.read()
    except OSError as exc:
        raise ValueError(f"{RUN_CONFIG_ENV} = {path!r}: the run-config file cannot be read: {exc}") from exc
    try:
        table = tomllib.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
        raise ValueError(f"{RUN_CONFIG_ENV} = {path!r}: the run-config file is not valid TOML (UTF-8): {exc}") from exc
    try:
        cfg = resolve_run_config(table)
    except ValueError as exc:
        raise ValueError(f"{RUN_CONFIG_ENV} = {path!r}: {exc}") from exc
    if cfg.biology is not None and table.get("parity") is True:              # WB1: biology runs on Wc
        raise ValueError(f"{RUN_CONFIG_ENV} = {path!r}: a [biology] table with parity = true is refused: biology runs use "
                         f"the corrected W (MERGE_SPEC v1.90 WB1)")
    if cfg.w_surface.value == "residual":
        if table.get("parity") is not True:
            raise ValueError(f"{RUN_CONFIG_ENV} = {path!r}: w_surface = \"residual\" (uncorrected W) is refused for particle "
                             f"runs; it is allowed only in the per-step parity tests of MERGE_SPEC v1.81 PX1 and the KELP "
                             f"multi-step records of class KX (v1.81 TF20, TF32), which set parity = true (D-248)")
        logging.getLogger("parcels.kelp.run").warning(
            "KELP path: parity run on uncorrected W (w_surface=residual, parity=true): allowed only for the per-step "
            "parity tests of MERGE_SPEC v1.81 PX1 and the KELP multi-step records of class KX (D-248)")
    return cfg


# ============================================================================================================== SoA
@dataclass(frozen=True, eq=False)
class KelpParticleSoA:
    """The particle SoA of the KELP path (MERGE_SPEC v1.13 ST1-ST8). Arrays are only written in place."""

    particle_id: I64
    lon: F64
    lat: F64
    z: F64
    t_release: F64
    kelp_status: I8
    failure_reason: I8
    slot_state: U8
    elem: I32
    state: I32

    @property
    def capacity(self) -> int:
        return int(self.particle_id.shape[0])


def allocate_soa(capacity: int) -> KelpParticleSoA:
    """A SoA of ``capacity`` FREE slots (MERGE_SPEC v1.13). ValueError if capacity < 1."""
    if isinstance(capacity, bool) or not isinstance(capacity, (int, np.integer)) or capacity < 1:
        raise ValueError(f"SoA capacity must be an integer >= 1, got {capacity!r}")
    n = int(capacity)
    return KelpParticleSoA(
        particle_id=np.full(n, -1, dtype=np.int64),
        lon=np.zeros(n, dtype=np.float64),
        lat=np.zeros(n, dtype=np.float64),
        z=np.zeros(n, dtype=np.float64),
        t_release=np.zeros(n, dtype=np.float64),
        kelp_status=np.zeros(n, dtype=np.int8),
        failure_reason=np.zeros(n, dtype=np.int8),
        slot_state=np.full(n, SlotState.FREE, dtype=np.uint8),
        elem=np.full(n, -1, dtype=np.int32),
        state=np.zeros(n, dtype=np.int32),
    )


def release_into_soa(soa: KelpParticleSoA, lon: F64, lat: F64, z: F64, t_release: F64, first_id: int) -> I64:
    """Write len(lon) new particles into the lowest FREE slots (MERGE_SPEC v1.13, v1.14 I2, v1.19 B1)."""
    arrays = {}
    for name, a in (("lon", lon), ("lat", lat), ("z", z), ("t_release", t_release)):
        a = np.asarray(a)
        if a.dtype != np.float64:
            raise ValueError(f"release_into_soa: {name} must be float64 (copied bit for bit, no cast), got {a.dtype}")
        if a.ndim != 1:
            raise ValueError(f"release_into_soa: {name} must be 1-D, got shape {a.shape}")
        arrays[name] = a
    n = arrays["lon"].shape[0]
    for name, a in arrays.items():
        if a.shape[0] != n:
            raise ValueError(f"release_into_soa: {name} has {a.shape[0]} values, lon has {n}")
    free = np.flatnonzero(soa.slot_state == SlotState.FREE)
    if free.shape[0] < n:
        raise ValueError(f"release_into_soa: {n} particles to release but only {free.shape[0]} FREE slots of "
                         f"{soa.capacity} (capacity exceeded; never a silent drop)")
    slots = free[:n].astype(np.int64)
    soa.particle_id[slots] = np.arange(int(first_id), int(first_id) + n, dtype=np.int64)
    soa.lon[slots] = arrays["lon"]
    soa.lat[slots] = arrays["lat"]
    soa.z[slots] = arrays["z"]
    soa.t_release[slots] = arrays["t_release"]
    soa.kelp_status[slots] = KelpStatus.NOT_RELEASED
    soa.failure_reason[slots] = FailureReason.NONE
    soa.slot_state[slots] = SlotState.PENDING
    soa.elem[slots] = -1
    soa.state[slots] = 0
    return slots


def _release_steps(soa: KelpParticleSoA, slots: np.ndarray, t_run_start: float, dt: float) -> np.ndarray:
    """release_step = (t_release - t_run_start) / dt of the given slots; ValueError naming the particle_id if it is
    not an exact integer (MERGE_SPEC v1.16 T5, OPEN-20 (a))."""
    rs = (soa.t_release[slots] - t_run_start) / dt
    bad = ~(rs == np.rint(rs))                      # also catches NaN / inf
    if bad.any():
        k = int(np.flatnonzero(bad)[0])
        raise ValueError(f"release time of particle_id {int(soa.particle_id[slots[k]])} is not on a step boundary: "
                         f"release_step = (t_release - t_run_start) / dt = {rs[k]!r} is not an integer "
                         f"(t_release = {soa.t_release[slots[k]]!r} s, dt = {dt!r} s)")
    return rs


def activate_pending(soa: KelpParticleSoA, step_i: int, t_run_start: float, dt: float) -> int:
    """PENDING -> ACTIVE (and NOT_RELEASED -> ALIVE) for release_step <= step_i (MERGE_SPEC v1.16 T4, T5)."""
    slots = np.flatnonzero(soa.slot_state == SlotState.PENDING)
    if slots.shape[0] == 0:
        return 0
    rs = _release_steps(soa, slots, t_run_start, dt)
    due = slots[rs <= step_i]
    soa.slot_state[due] = SlotState.ACTIVE
    soa.kelp_status[due] = KelpStatus.ALIVE
    return int(due.shape[0])


def derive_parcels_state(status_before: I8, status_after: I8, reason_after: I8) -> I32:
    """Parcels ``state`` (int32) from the KELP codes of one step (MERGE_SPEC v1.12 table and rules)."""
    b = np.asarray(status_before).astype(np.int16)
    a = np.asarray(status_after).astype(np.int16)
    r = np.asarray(reason_after).astype(np.int16)
    out = np.full(b.shape, -1, dtype=np.int32)
    ALIVE, BEACHED = int(KelpStatus.ALIVE), int(KelpStatus.BEACHED)
    OUTSIDE, NOT_REL = int(KelpStatus.OUTSIDE), int(KelpStatus.NOT_RELEASED)
    NONE, INTERP, OOB = int(FailureReason.NONE), int(FailureReason.INTERPOLATION_FAILED), int(FailureReason.OUT_OF_BOUNDS)
    out[(b == ALIVE) & (a == ALIVE) & (r == NONE)] = 0
    out[(b == ALIVE) & (a == OUTSIDE) & (r == INTERP)] = 51
    out[(b == ALIVE) & (a == OUTSIDE) & (r == OOB)] = 60
    out[(b == OUTSIDE) & (a == OUTSIDE) & ((r == INTERP) | (r == OOB))] = 0
    out[(b == NOT_REL) & ((a == NOT_REL) | (a == ALIVE)) & (r == NONE)] = 0
    out[(a == BEACHED) & (r == NONE)] = 0
    DEAD = int(KelpStatus.DEAD)                                              # BS5: formed on biology runs only
    out[((b == ALIVE) | (b == DEAD)) & (a == DEAD) & (r == NONE)] = 0
    bad = out < 0
    if bad.any():
        idx = np.flatnonzero(bad.ravel())[0]
        raise ValueError(f"derive_parcels_state: slot {int(idx)} has the code pair (status_before, status_after, "
                         f"reason_after) = ({int(b.ravel()[idx])}, {int(a.ravel()[idx])}, {int(r.ravel()[idx])}), "
                         f"which the KELP path never writes")
    return out


# ======================================================================================================== time bracket
@dataclass(frozen=True)
class TimeBracket:
    """KELP ``_resolve_time_bracket``'s 5-tuple in the fork (MERGE_SPEC v1.16 T2)."""

    idx_a: int
    idx_b: int
    t_a: float
    t_b: float
    t_wrapped: float


def resolve_time_bracket(t: float, file_times: F64, on_exhausted: Literal["stop", "cycle"],
                         direction: int) -> TimeBracket | None:
    """Exactly KELP's ``_resolve_time_bracket(t, file_times, len(file_times), on_exhausted, direction)`` (same
    float64 expression order, same 1e-6 s tolerances; kelp/tracking.py:2696-2762)."""
    sim_time = t
    n_time_total = len(file_times)
    t_start = file_times[0]
    t_end = file_times[-1]

    if on_exhausted == "cycle":
        last_dt = file_times[-1] - file_times[-2] if n_time_total > 1 else 1.0
        total_span = t_end - t_start + last_dt
        sim_time_wrapped = t_start + ((sim_time - t_start) % total_span)
    else:
        sim_time_wrapped = sim_time
        if sim_time_wrapped < t_start - 1e-6 or sim_time_wrapped > t_end + 1e-6:
            return None

    idx_b = int(np.searchsorted(file_times, sim_time_wrapped, side="right"))
    idx_a = idx_b - 1

    if on_exhausted == "cycle":
        idx_a_mod = idx_a % n_time_total
        idx_b_mod = idx_b % n_time_total
    else:
        idx_a_mod = max(0, min(idx_a, n_time_total - 1))
        idx_b_mod = max(0, min(idx_b, n_time_total - 1))

    ta = file_times[idx_a_mod]
    tb = file_times[idx_b_mod]
    if on_exhausted == "cycle" and tb <= ta:
        last_dt = file_times[-1] - file_times[-2] if n_time_total > 1 else 1.0
        tb = ta + last_dt

    if direction < 0 and sim_time_wrapped <= ta + 1e-6:
        idx_b_new = idx_a_mod
        if on_exhausted == "cycle":
            idx_a_new = (idx_a_mod - 1) % n_time_total
        else:
            idx_a_new = idx_a_mod - 1
        if idx_a_new < 0 or idx_a_new == idx_b_new:
            return TimeBracket(idx_b_new, idx_b_new, float(ta), float(ta), float(sim_time_wrapped))
        ta_new = file_times[idx_a_new]
        tb_new = file_times[idx_b_new]
        if tb_new <= ta_new:
            last_dt = (file_times[-1] - file_times[-2] if n_time_total > 1 else 1.0)
            tb_new = ta_new + last_dt
        return TimeBracket(idx_a_new, idx_b_new, float(ta_new), float(tb_new), float(tb_new))

    return TimeBracket(idx_a_mod, idx_b_mod, float(ta), float(tb), float(sim_time_wrapped))


@dataclass(frozen=True)
class VelocityPayload:
    """What KELP hands to ``nemo_cgrid3d_step`` for a step starting at t, as record indices (MERGE_SPEC v1.16)."""

    idx_vel: int
    idx_vel_next: int
    dt_to_next: float


def _alpha(bracket: TimeBracket) -> float:
    interval = bracket.t_b - bracket.t_a
    return (bracket.t_wrapped - bracket.t_a) / interval if interval > 0 else 0.0


def _payload_of(bracket: TimeBracket, direction: int) -> VelocityPayload:
    """KELP ``_build_vel_payload`` indices and dt_to_next from a bracket (tracking.py:2834-2904)."""
    if bracket.idx_a == bracket.idx_b:
        return VelocityPayload(bracket.idx_a, -1, 0.0)
    if direction >= 0:
        return VelocityPayload(bracket.idx_a, bracket.idx_b, bracket.t_b - bracket.t_wrapped)
    dt_to_prev = bracket.t_wrapped - bracket.t_a
    if dt_to_prev <= 1e-6:
        return VelocityPayload(bracket.idx_a, -1, 0.0)
    return VelocityPayload(bracket.idx_a, bracket.idx_a, dt_to_prev)


def velocity_payload(t: float, file_times: F64, on_exhausted: Literal["stop", "cycle"],
                     direction: int) -> VelocityPayload:
    """The payload KELP's run loop builds for a step starting at t (MERGE_SPEC v1.16)."""
    bracket = resolve_time_bracket(t, file_times, on_exhausted, direction)
    if bracket is None:
        raise ValueError(f"no time bracket for t = {t!r} s: outside the forcing records "
                         f"[{file_times[0]!r}, {file_times[-1]!r}] s in stop mode")
    return _payload_of(bracket, direction)


# ======================================================================================================= T/S/W reader
_TSW_KIND = {"votemper": "T", "vosaline": "S", "vovecrtz": "W"}


def read_tsw(path: str | PathLike, variable: str, record: int, mesh: ConvertedMesh) -> F32:
    """One record of a raw T / S / W forcing variable, land decoded to NaN, wet-point markers refused
    (MERGE_SPEC v1.7 L2 / L3 / L5, v1.26 R6)."""
    import netCDF4

    from parcels.kelp import interfaces as ki

    kind = _TSW_KIND.get(variable, "T")          # any other name is a temperature (MERGE_SPEC v1.85 TS1)
    with netCDF4.Dataset(str(path)) as ds:
        if variable not in ds.variables:
            raise ValueError(f"read_tsw: variable {variable!r} not found in {path}")
        v = ds.variables[variable]
        v.set_auto_maskandscale(False)
        # L5: dtype and packing attributes, before any value is used
        if np.dtype(v.dtype) not in (np.dtype(np.float32), np.dtype(np.float64)):
            raise ValueError(f"{variable} ({kind}): packed or non-float forcing (dtype {np.dtype(v.dtype).name}) is "
                             f"refused; only float32 and float64 are accepted (MERGE_SPEC v1.7 L5)")
        for name, ident in (("scale_factor", 1.0), ("add_offset", 0.0)):
            if name in v.ncattrs() and not np.all(np.asarray(v.getncattr(name), dtype=np.float64) == ident):
                raise ValueError(f"{variable} ({kind}): packed forcing, {name} = "
                                 f"{np.asarray(v.getncattr(name)).tolist()!r} (only {name} = {ident} is accepted, "
                                 f"MERGE_SPEC v1.7 L5)")
        fill = v.getncattr("_FillValue") if "_FillValue" in v.ncattrs() else None
        n_rec = v.shape[0]
        if not 0 <= int(record) < n_rec:
            raise ValueError(f"read_tsw: record {record} outside 0..{n_rec - 1} of {variable} in {path}")
        raw = np.asarray(v[int(record)])
    nlev = np.asarray(mesh.nlev)
    if raw.ndim != 3 or raw.shape[1:] != nlev.shape:
        raise ValueError(f"read_tsw: {variable} record has shape {raw.shape}, the mesh is {nlev.shape} (ny, nx)")
    # AU8 (MERGE_SPEC v1.7 L3, v1.41): inf or a non-fill value with |value| > 1e30 is refused WITH its location
    fill_val = np.float32(ki.NC_FILL_FLOAT32 if fill is None else float(fill)).astype(raw.dtype)
    with np.errstate(invalid="ignore"):
        garbage = np.isinf(raw) | ((np.abs(raw) > 1e30) & ~(raw == fill_val))
    if garbage.any():
        k, j, i = (int(a) for a in np.argwhere(garbage)[0])
        raise ValueError(f"{variable} record {record}: inf or non-fill value {raw[k, j, i]!r} with |value| > 1e30 at "
                         f"(k, j, i) = {(k, j, i)} (MERGE_SPEC v1.7 L3)")
    dec = ki.decode_land(raw, kind, None if fill is None else float(fill))
    wet = np.arange(raw.shape[0])[:, None, None] < nlev[None]
    if kind in ("T", "S"):                       # AU7: T, S are refused at element cells only (1 <= j < ny, 1 <= i < nx)
        element = np.zeros(nlev.shape, dtype=bool)
        element[1:, 1:] = True
        wet = wet & element[None]
    refused = np.isnan(dec) & wet
    if refused.any():
        k, j, i = (int(a) for a in np.argwhere(refused)[0])
        raise ValueError(f"{variable} record {record}: land marker (fill value or NaN) at derived wet point "
                         f"(k, j, i) = {(k, j, i)} (MERGE_SPEC v1.7 L3)")
    return dec


# ==================================================================================================== record forcing
def _seam_depths(mesh):
    from parcels.gpu import interfaces as gi
    return (gi.interface_depth(mesh.zw, mesh.nlev, mesh.e3b), gi.column_depth(mesh.zw, mesh.nlev, mesh.e3b))


def _build_record(ds, record: int, mesh, config: KelpRunConfig, d=None, H=None):
    from parcels.gpu import interfaces as gi
    from parcels.gpu.step import interfaces as si
    from parcels.kelp import interfaces as ki

    u, v = ki.face_velocities_from_sgrid(ds, record, mesh)
    flux_u, flux_v = ki.face_fluxes(u, v, mesh)
    if config.w_source is gi.WSource.CONTINUITY:
        w_cont = gi.w_from_continuity(flux_u, flux_v, mesh.area, mesh.nlev)
        w_file_up = None
    else:
        w_cont = None
        w_file_up = read_tsw(config.w_file, "vovecrtz", record, mesh)
    if d is None or H is None:
        d, H = _seam_depths(mesh)
    w = gi.w_at_seam(w_cont, w_file_up, config.w_source, config.w_surface, d, H, mesh.nlev)
    return si.RecordVelocity(record, u, v, w)


def build_record_velocity(ds, record: int, mesh: ConvertedMesh, config: KelpRunConfig) -> RecordVelocity:
    """The step's velocities of one record (MERGE_SPEC v1.26 F1-F5), Phase 1 functions composed in order."""
    return _build_record(ds, record, mesh, config)


# ========================================================================================================= kernel mark
def AdvectionRK4_3D_KELP(particles, fieldset) -> None:   # noqa: N802 (Parcels kernel naming)
    """The user-facing KELP kernel (MERGE_SPEC v1.24 K1-K3): recognised by identity, never run as a function."""
    raise RuntimeError("AdvectionRK4_3D_KELP is a marker: it runs only as the first kernel of ParticleSet.execute "
                       "(the KELP path); it cannot be called directly")


# ================================================================================================== built-in lifetime (BL2)
def lifetime_steps(lifetime_s: float, dt: float) -> int:
    """K_T of MERGE_SPEC v1.79 BL2: the smallest integer k >= 1 with k * abs(dt) >= lifetime_s, compared on exact values
    (rational arithmetic: lifetime_s is a float64, abs(dt) a whole number of seconds)."""
    from fractions import Fraction

    a = int(abs(dt))
    return max(1, math.ceil(Fraction(float(lifetime_s)) / a))


class _RetireSchedule:
    """BL5: the retirement schedule (n_del, slot, particle_id) in n_del order, a growable buffer with a head index. Appends
    are O(appended) amortised; the head is read once per step (one integer comparison)."""

    def __init__(self, size: int = 1024):
        self.n_del = np.empty(size, dtype=np.int64)
        self.slot = np.empty(size, dtype=np.int64)
        self.pid = np.empty(size, dtype=np.int64)
        self.head = 0
        self.tail = 0

    def __len__(self) -> int:
        return self.tail - self.head

    def due(self, step_i: int) -> bool:
        return self.head < self.tail and int(self.n_del[self.head]) <= step_i

    def append(self, n_del: np.ndarray, slot: np.ndarray, pid: np.ndarray) -> None:
        k = int(n_del.shape[0])
        if k == 0:
            return
        if self.tail + k > self.n_del.shape[0]:
            live = self.tail - self.head
            size = max(2 * self.n_del.shape[0], 2 * (live + k))
            for name in ("n_del", "slot", "pid"):
                old = getattr(self, name)
                new = np.empty(size, dtype=np.int64)
                new[:live] = old[self.head:self.tail]
                setattr(self, name, new)
            self.head, self.tail = 0, live
        last = int(self.n_del[self.tail - 1]) if self.tail > self.head else None
        t0 = self.tail
        self.n_del[t0:t0 + k] = n_del
        self.slot[t0:t0 + k] = slot
        self.pid[t0:t0 + k] = pid
        self.tail = t0 + k
        if (last is not None and int(n_del.min()) < last) or (k > 1 and (np.diff(n_del) < 0).any()):
            order = np.argsort(self.n_del[self.head:self.tail], kind="stable")
            for name in ("n_del", "slot", "pid"):
                arr = getattr(self, name)
                arr[self.head:self.tail] = arr[self.head:self.tail][order]

    def pop(self, step_i: int):
        """The entries with n_del <= step_i, removed: (slots, particle ids)."""
        end = self.head + int(np.searchsorted(self.n_del[self.head:self.tail], step_i, side="right"))
        slots, pids = self.slot[self.head:end].copy(), self.pid[self.head:end].copy()
        self.head = end
        if self.head == self.tail:
            self.head = self.tail = 0
        return slots, pids


def _schedule_activated(run: _KelpRun, slots: np.ndarray, rel_steps: np.ndarray) -> None:
    """BL5: append the slots activated in this step (K5 (1)) with n_del = r + K_T - 1."""
    if run.lifetime_k is None or slots.shape[0] == 0:
        return
    slots = np.asarray(slots, dtype=np.int64)
    run.schedule.append(np.asarray(rel_steps, dtype=np.int64) + (run.lifetime_k - 1), slots, run.soa.particle_id[slots])


def _schedule_from_soa(run: _KelpRun) -> None:
    """BL7: rebuild the schedule at resume from the ACTIVE slots of the SoA (r from t_release, T5)."""
    run.schedule = _RetireSchedule()
    if run.lifetime_k is None:
        return
    soa = run.soa
    slots = np.flatnonzero(soa.slot_state == SlotState.ACTIVE).astype(np.int64)
    if slots.shape[0] == 0:
        return
    r = np.rint(_release_steps(soa, slots, run.t_run_start, run.dt)).astype(np.int64)
    order = np.argsort(r, kind="stable")
    _schedule_activated(run, slots[order], r[order])


def _retire_due(run: _KelpRun, step_i: int):
    """K5 (6a) / BL2-BL5: the slots whose retirement step is step_i, ascending, or None. Entries whose slot no longer holds the
    particle or is no longer ACTIVE are skipped. Writes nothing."""
    sch = run.schedule
    if not sch.due(step_i):
        return None
    slots, pids = sch.pop(step_i)
    soa = run.soa
    ok = (soa.particle_id[slots] == pids) & (soa.slot_state[slots] == SlotState.ACTIVE)
    slots = slots[ok]
    if slots.shape[0] == 0:
        return None
    return np.sort(slots)


# ====================================================================================================== run state (K3)
_MESH_CACHE: dict = {}


def _file_key(path) -> tuple:
    p = os.path.realpath(os.fspath(path))
    st = os.stat(p)
    return (p, st.st_mtime_ns, st.st_size)


def _resolve_backend():
    """K3 (1) (MERGE_SPEC v1.75 GB3): the grid backend of a set, once per set. Every mesh for which ``detect_layout`` returns a
    ``KelpLayout`` is of the grid family "nemo" (GB2), so the name passed is "nemo"."""
    from parcels.gpu.backend import interfaces as bi

    return bi.resolve_grid_backend("nemo")


def _converted_and_step_mesh(mesh_path: str, need_step: bool = True, backend=None):
    """The backend's convert_mesh (and build_step_mesh) of a mesh file, cached per file identity (the objects are immutable
    by convention; saves the repeated conversion of one file across particle sets)."""
    if backend is None:
        backend = _resolve_backend()
    key = _file_key(mesh_path)
    ent = _MESH_CACHE.get(key)
    if ent is None:
        ent = {"mesh": backend.convert_mesh(mesh_path), "step": None}
        _MESH_CACHE.clear()                          # keep at most one file: the meshes are large
        _MESH_CACHE[key] = ent
    if need_step and ent["step"] is None:
        ent["step"] = backend.build_step_mesh(ent["mesh"])
    return ent["mesh"], ent["step"]


def _bits_equal(a, b) -> bool:
    a = np.ascontiguousarray(a, dtype=np.float64)
    b = np.ascontiguousarray(b, dtype=np.float64)
    return a.shape == b.shape and bool(np.array_equal(a.view(np.int64), b.view(np.int64)))


class _KelpRun:
    """State of one ParticleSet on the KELP path (kept as ``pset._kelp``)."""

    def __init__(self):
        self.soa = None
        self.config = None
        self.mesh_source = None
        self.mesh = None
        self.step_mesh = None
        self.d = None
        self.H = None
        self.ds = None
        self.file_times = None
        self.t_run_start = 0.0
        self.dt = 0.0
        self.time_dir = 1.0
        self.t = 0.0
        self.next_id = 0                 # 1 + the largest particle_id ever assigned (MERGE_SPEC v1.33 SL6)
        self.lookahead = 0               # L = floor(RELEASE_LOOKAHEAD_S / abs(dt)) (SL2)
        self.queue = _empty_queue()      # particles without a slot, in (release_step, particle_id) order (SL2)
        self.sorted_ids = np.empty(0, dtype=np.int64)       # id -> slot map of the slots that hold an id
        self.sorted_slots = np.empty(0, dtype=np.int64)
        self._row_ids = None             # the Parcels particle_id array the row -> slot cache was built for (SB2 (1))
        self._row_slots = np.empty(0, dtype=np.int64)
        self._row_of_id = None           # dense id -> Parcels row map (or None when ids are too sparse)
        self._row_pending: list = []     # (ids, slots) of release writes since the cache was built
        self.device = "cpu"              # resolve_device() at K3 (1) / at resume (MERGE_SPEC v1.47 DM5, v1.54 RD2)
        self.backend = None              # the set's GridBackend, resolved once at K3 (1) (MERGE_SPEC v1.75 GB3)
        self.output_mode = "sync"        # resolve_output_mode() at K3 (1) / at resume (MERGE_SPEC v1.72 AO2)
        self.out = None                  # parcels.gpu.stream._stream.OutputState once the set has written output (AO8)
        self._host_step = None           # the host StepMesh of the run (GPU sets keep the device one in ``step_mesh``)
        self.gpu = None                  # the _GpuSet of a set with device "cuda" (parcels.gpu.device._device)
        self.pending_slots = np.empty(0, dtype=np.int64)    # GPU path: PENDING slots and their release steps, step ascending
        self.pending_steps = np.empty(0, dtype=np.int64)
        self.queued = np.zeros(0, dtype=bool)               # SB2 (2): queued[id] is True iff the particle is in the queue
        self.lifetime_k = None           # K_T of the built-in lifetime (BL2), None = off (BL8)
        self.schedule = _RetireSchedule()  # BL5: (n_del, slot, particle_id) in n_del order, filled at activation
        self.bio = None                  # parcels.gpu.bio._bio.BiologyRunState of a set with [biology] (else None, BS14)
        self.bio_nsub = None             # constant Kz: the RW4 sub-step counts (ny, nx)
        self.bio_origin_s = 0.0          # SN5: the clock origin's seconds after its UTC midnight
        self.sun_origin = None           # SN2: the clock origin's date (astronomical, v_max > 0), else None: no sun table
        self.sun = None                  # SN2: (days after the origin's date, SunTable) of the last step's UTC date
        self.tracers: dict = {}          # record -> RecordTracer, beside ``cache`` (TS1, TR3; CPU path)
        self.kz_records: dict = {}       # record -> KzRecord in Kz file mode (KZ8; CPU path)
        self.exec_end = None             # end time of the running ParticleSet.execute (biology: TS4's INFO line)
        self.log_lines: list = []
        self.cache: dict = {}
        self.n_record_builds = 0
        self.build_counts: dict = {}

    def host_step_mesh(self):
        """The host step mesh of the run: the one built for it, or an equal one from the backend's ``build_step_mesh`` on the
        set's converted mesh (MERGE_SPEC v1.75 GB8; deterministic)."""
        if self._host_step is None:
            self._host_step = self.backend.build_step_mesh(self.mesh)
        return self._host_step

    def mark_queued(self, ids: np.ndarray, value: bool) -> None:
        """SB2 (2): the per-particle queue flag, set at queue push and cleared at pop (no ``np.isin`` against the queue)."""
        ids = np.asarray(ids, dtype=np.int64)
        if ids.shape[0] == 0:
            return
        top = int(ids.max())
        if top >= self.queued.shape[0]:
            grown = np.zeros(max(top + 1, 2 * self.queued.shape[0]), dtype=bool)
            grown[:self.queued.shape[0]] = self.queued
            self.queued = grown
        self.queued[ids] = value

    def is_queued(self, ids: np.ndarray) -> np.ndarray:
        ids = np.asarray(ids, dtype=np.int64)
        out = np.zeros(ids.shape, dtype=bool)
        ok = (ids >= 0) & (ids < self.queued.shape[0])
        out[ok] = self.queued[ids[ok]]
        return out

    def rebuild_map(self) -> None:
        ids = self.soa.particle_id
        sel = np.flatnonzero(ids >= 0)
        order = np.argsort(ids[sel], kind="stable")
        self.sorted_ids = ids[sel][order]
        self.sorted_slots = sel[order].astype(np.int64)

    def lookup(self, ids: np.ndarray) -> np.ndarray:
        """Slot of each id, -1 for an id without a slot (a queued particle)."""
        ids = np.asarray(ids, dtype=np.int64)
        out = np.full(ids.shape, -1, dtype=np.int64)
        if self.sorted_ids.shape[0] == 0 or ids.shape[0] == 0:
            return out
        pos = np.minimum(np.searchsorted(self.sorted_ids, ids), self.sorted_ids.shape[0] - 1)
        hit = self.sorted_ids[pos] == ids
        out[hit] = self.sorted_slots[pos[hit]]
        return out


def _row_slots(run: _KelpRun, ids: np.ndarray) -> np.ndarray:
    """Slot of each Parcels row (-1 for a queued particle), cached (MERGE_SPEC v1.63 SB2 (1)). ``ids`` is the set's
    ``particle_id`` array; every change of Parcels' row set (``add``, ``remove_indices``) makes a new array object, which
    rebuilds the cache; a release write updates it for the released rows only. The returned array is not to be modified."""
    ids = np.asarray(ids)
    cached = run._row_ids is ids and run._row_slots.shape[0] == ids.shape[0]
    if cached and run._row_pending:
        pend, run._row_pending = run._row_pending, []
        ok = run._row_of_id is not None
        if ok:
            for rel_ids, rel_slots in pend:
                if rel_ids.size and (int(rel_ids.min()) < 0 or int(rel_ids.max()) >= run._row_of_id.shape[0]):
                    ok = False
                    break
                rows = run._row_of_id[rel_ids]
                if (rows < 0).any():
                    ok = False
                    break
                run._row_slots[rows] = rel_slots
        cached = ok
    if not cached:
        ids64 = np.asarray(ids, dtype=np.int64)
        run._row_slots = run.lookup(ids64)
        run._row_ids = ids
        run._row_pending = []
        n = ids64.shape[0]
        top = int(ids64.max()) if n else -1
        if n and int(ids64.min()) >= 0 and top < 8 * n + 1024:
            run._row_of_id = np.full(top + 1, -1, dtype=np.int64)
            run._row_of_id[ids64] = np.arange(n, dtype=np.int64)
        else:
            run._row_of_id = None
    return run._row_slots


def _empty_queue() -> dict:
    return {"id": np.empty(0, np.int64), "lon": np.empty(0, np.float64), "lat": np.empty(0, np.float64),
            "z": np.empty(0, np.float64), "t": np.empty(0, np.float64), "step": np.empty(0, np.int64)}


def _exact_steps(t_release: np.ndarray, t_run_start: float, dt: float, ids: np.ndarray) -> np.ndarray:
    """release_step = (t_release - t_run_start) / dt as int64; ValueError naming the ids if one is not an exact integer
    (MERGE_SPEC v1.16 T5, OPEN-20 (a))."""
    rs = (t_release - t_run_start) / dt
    bad = ~(rs == np.rint(rs))                      # also catches NaN / inf
    if bad.any():
        raise ValueError(f"release time of particle_id {ids[bad][:10].tolist()} is not on a step boundary: release_step = "
                         f"(t_release - t_run_start) / dt is not an integer (t_release = {t_release[bad][:3].tolist()!r} s, "
                         f"t_run_start = {t_run_start!r} s, dt = {dt!r} s)")
    return rs.astype(np.int64)


def _sorted_queue(ids, lon, lat, z, t, step) -> dict:
    order = np.lexsort((ids, step))                 # (release_step, particle_id) ascending (SL2)
    return {"id": ids[order].copy(), "lon": lon[order].copy(), "lat": lat[order].copy(), "z": z[order].copy(),
            "t": t[order].copy(), "step": step[order].copy()}


def _fieldset_nodes(fieldset):
    """(grid, ds, node lon, node lat) of the fieldset grid carrying U (MERGE_SPEC v1.24 K3 (2))."""
    try:
        grid = fieldset.U.grid
        ds = grid._ds
        lon, lat = np.asarray(ds["lon"].values), np.asarray(ds["lat"].values)
    except Exception as exc:                                   # noqa: BLE001
        raise ValueError(f"the KELP path needs a fieldset with U on an SGRID grid with node lon / lat "
                         f"(nemo_to_sgrid): {type(exc).__name__}: {exc}") from exc
    return grid, ds, lon, lat


def _infer_mesh_from_fieldset(ds, lon, lat, backend=None):
    """K3 (1) (a): (candidate path or None, reason)."""
    src_lon = ds["lon"].encoding.get("source")
    src_lat = ds["lat"].encoding.get("source")
    if not (isinstance(src_lon, str) and src_lon and isinstance(src_lat, str) and src_lat):
        return None, "no source recorded"
    if src_lon != src_lat:
        return None, f"sources differ ({src_lon!r} vs {src_lat!r})"
    try:
        mesh, _ = _converted_and_step_mesh(src_lon, need_step=False, backend=backend)
    except Exception as exc:                                   # noqa: BLE001
        return None, f"convert_mesh raised {type(exc).__name__}: {exc}"
    if not (_bits_equal(mesh.glamf, lon) and _bits_equal(mesh.gphif, lat)):
        return None, "glamf, gphif differ"
    return src_lon, ""


def _resolve_setup_config(ds, lon, lat, backend=None):
    """K3 (1): (config, mesh_source) and the logged reason line (or None)."""
    if RUN_CONFIG_ENV in os.environ:
        return load_run_config(), "file", None
    candidate, reason = _infer_mesh_from_fieldset(ds, lon, lat, backend)
    if candidate is not None:
        return resolve_run_config({"mesh_path": candidate}), "fieldset", None
    try:
        cfg = load_run_config()
    except ValueError as exc:
        raise ValueError(f"{exc}; the mesh was not inferred from the fieldset: {reason}") from exc
    return cfg, "env", f"KELP path: mesh not inferred from the fieldset: {reason}"


def _check_mesh(config, mesh_source, ds, lon, lat, backend=None):
    """K3 (2): the mesh file exists, matches the fieldset's nodes bit for bit, and U / V have the nemo_to_sgrid dims.
    Returns (ConvertedMesh, StepMesh)."""
    if not os.path.exists(config.mesh_path):
        raise ValueError(f"mesh_path {config.mesh_path!r} ({mesh_source}) does not exist")
    mesh, step_mesh = _converted_and_step_mesh(config.mesh_path, backend=backend)
    if not (_bits_equal(mesh.glamf, lon) and _bits_equal(mesh.gphif, lat)):
        raise ValueError(f"mesh_path does not match the fieldset: glamf / gphif of {config.mesh_path!r} (mesh source: "
                         f"{mesh_source}) differ from the fieldset's node lon / lat")
    for name, dims in (("U", ("time", "depth_center", "y_center", "x")), ("V", ("time", "depth_center", "y", "x_center"))):
        if name not in ds or tuple(ds[name].dims) != dims:
            raise ValueError(f"the KELP path needs {name} on dims {dims} as nemo_to_sgrid makes them (MERGE_SPEC "
                             f"v1.2); got {tuple(ds[name].dims) if name in ds else 'no ' + name}")
    return mesh, step_mesh


def _record_times(fieldset, ds) -> F64:
    """K3 (4): the record times, float64 s from record 0."""
    from parcels._core.utils.time import timedelta_to_float

    ti = fieldset.time_interval
    if "time" not in ds.coords or (ti is None and np.asarray(ds["time"].values).shape[0] != 1):
        raise ValueError("the KELP path needs a fieldset with a time axis (record times)")
    origin = ti.left if ti is not None else np.asarray(ds["time"].values)[0]       # one record: no interval, origin = it
    file_times = np.ascontiguousarray(timedelta_to_float(np.asarray(ds["time"].values) - origin), dtype=np.float64)
    if file_times.ndim != 1 or file_times.shape[0] < 1 or (file_times.shape[0] > 1 and not (np.diff(file_times) > 0).all()):
        raise ValueError(f"record times must be strictly increasing, got {file_times!r}")
    return file_times


def _resolve_run_device() -> str:
    """K3 (1) / RD2: the build of the run (``resolve_device``). "cuda": a usable device is required (DM5, no silent fallback);
    the CUDA context is created here, on the calling thread (CX3)."""
    from parcels.gpu.device import interfaces as di

    device = di.resolve_device()
    if device == "cuda":
        from parcels.gpu.device import _device

        _device.check_cuda_usable()
    return device


def _resolve_output_mode(device: str) -> str:
    """K3 (1) (MERGE_SPEC v1.72 AO2): the output mode of the set (``PARCELS_KELP_OUTPUT_MODE``), read once; ValueError for an
    invalid value, before any state of the set exists."""
    from parcels.gpu.stream import interfaces as si

    return si.resolve_output_mode(os.environ, device)


# ============================================================================================ biology setup (Phase 6)
def _check_temperature_file(settings, run: _KelpRun) -> None:
    """TS1, BC1 at K3: the temperature file and variable; the time axis equals the fieldset's (F3's rule)."""
    import xarray as xr

    path, var = settings.temperature_file, settings.temperature_variable
    if not os.path.isfile(path):
        raise ValueError(f"[biology] temperature_file {path!r} does not exist (MERGE_SPEC v1.85 TS1)")
    try:
        nc = xr.open_dataset(path, decode_times=True, mask_and_scale=False)
    except Exception as exc:                                                           # noqa: BLE001
        raise ValueError(f"[biology] temperature_file {path!r} cannot be read: {type(exc).__name__}: {exc}") from exc
    with nc:
        if var not in nc.variables:
            raise ValueError(f"[biology] temperature_variable {var!r} is not a variable of {path!r} (MERGE_SPEC v1.85 TS1)")
        v = nc[var]
        if v.ndim != 4:
            raise ValueError(f"[biology] temperature_variable {var!r} has dims {v.dims}, expected (time, depth, y, x) "
                             f"(MERGE_SPEC v1.84 BC1)")
        if v.dtype != np.float32:
            raise ValueError(f"[biology] temperature_variable {var!r} is {v.dtype.name}; the tracer holds stored float32 "
                             f"values (MERGE_SPEC v1.85 TS1)")
        tdim, shape = v.dims[0], tuple(v.shape[1:])
        if tdim not in nc.variables:
            raise ValueError(f"[biology] temperature_file {path!r}: no time coordinate {tdim!r} (MERGE_SPEC v1.85 TS1)")
        t_times = np.asarray(nc[tdim].values)
    f_times = np.asarray(run.ds["time"].values)
    if t_times.shape[0] != f_times.shape[0]:
        raise ValueError(f"[biology] temperature_file {path!r} has {t_times.shape[0]} records, the fieldset has "
                         f"{f_times.shape[0]}: the time axes must be equal (MERGE_SPEC v1.85 TS1)")
    try:
        differ = np.flatnonzero(t_times != f_times)
    except Exception as exc:                                                           # noqa: BLE001
        raise ValueError(f"[biology] temperature_file {path!r}: the record times cannot be compared with the fieldset's "
                         f"({type(exc).__name__}: {exc}; MERGE_SPEC v1.85 TS1)") from exc
    if differ.shape[0]:
        k = int(differ[0])
        raise ValueError(f"[biology] temperature_file {path!r}: the time axis differs from the fieldset's at record {k} "
                         f"({t_times[k]} vs {f_times[k]}; MERGE_SPEC v1.85 TS1)")
    want = tuple(int(a) for a in run.backend.record_shape(run.mesh))
    if shape != want:
        raise ValueError(f"[biology] temperature_file {path!r} has (depth, y, x) = {shape}, the mesh has {want} "
                         f"(MERGE_SPEC v1.85 TS1)")


def _check_kz_file(settings, run: _KelpRun) -> None:
    """KZ2 at K3 (file mode): kz_file and kz_variable, dims (time, depthw, y, x) equal to the mesh's (K, ny, nx) (by order,
    names free), float32 and not packed, and a time axis equal to the fieldset's (F3's rule). Every ValueError names
    ``kz_file``. The values are not read here."""
    import xarray as xr

    path, var = settings.kz_file, settings.kz_variable
    where = f"[biology] kz_file {path!r}"
    if not os.path.isfile(path):
        raise ValueError(f"{where} does not exist (MERGE_SPEC v1.89 KZ2)")
    try:
        nc = xr.open_dataset(path, decode_times=True, mask_and_scale=False)
    except Exception as exc:                                                           # noqa: BLE001
        raise ValueError(f"{where} cannot be read: {type(exc).__name__}: {exc}") from exc
    with nc:
        if var not in nc.variables:
            raise ValueError(f"{where}: kz_variable {var!r} is not a variable of it (MERGE_SPEC v1.89 KZ2)")
        v = nc[var]
        if v.ndim != 4:
            raise ValueError(f"{where}: kz_variable {var!r} has dims {v.dims}, expected (time, depthw, y, x) "
                             f"(MERGE_SPEC v1.89 KZ2)")
        if v.dtype != np.float32:
            raise ValueError(f"{where}: kz_variable {var!r} is packed or not float32 (dtype {v.dtype.name}) "
                             f"(MERGE_SPEC v1.89 KZ2)")
        for name, ident in (("scale_factor", 1.0), ("add_offset", 0.0)):
            if name in v.attrs and not np.all(np.asarray(v.attrs[name], dtype=np.float64) == ident):
                raise ValueError(f"{where}: kz_variable {var!r} is packed, {name} = "
                                 f"{np.asarray(v.attrs[name]).tolist()!r} (MERGE_SPEC v1.89 KZ2)")
        tdim, shape = v.dims[0], tuple(v.shape[1:])
        if tdim not in nc.variables:
            raise ValueError(f"{where}: no time coordinate {tdim!r} (MERGE_SPEC v1.89 KZ2)")
        k_times = np.asarray(nc[tdim].values)
    f_times = np.asarray(run.ds["time"].values)
    if k_times.shape[0] != f_times.shape[0]:
        raise ValueError(f"{where} has {k_times.shape[0]} records, the fieldset has {f_times.shape[0]}: the time axes must "
                         f"be equal (MERGE_SPEC v1.89 KZ2)")
    try:
        differ = np.flatnonzero(k_times != f_times)
    except Exception as exc:                                                           # noqa: BLE001
        raise ValueError(f"{where}: the record times cannot be compared with the fieldset's ({type(exc).__name__}: {exc}; "
                         f"MERGE_SPEC v1.89 KZ2)") from exc
    if differ.shape[0]:
        k = int(differ[0])
        raise ValueError(f"{where}: the time axis differs from the fieldset's at record {k} ({k_times[k]} vs {f_times[k]}; "
                         f"MERGE_SPEC v1.89 KZ2)")
    want = tuple(int(a) for a in run.backend.record_shape(run.mesh))
    if shape != want:
        raise ValueError(f"{where} has (depthw, y, x) = {shape}, the mesh has {want} (MERGE_SPEC v1.89 KZ2)")


def _clock_origin(fieldset, ds):
    """The clock origin (record 0) as the fieldset holds it."""
    ti = fieldset.time_interval
    return ti.left if ti is not None else np.asarray(ds["time"].values)[0]


def _origin_offset_s(fieldset, ds, clock_mode: bool) -> float:
    """SN5: seconds of the clock origin (record 0) after its UTC midnight."""
    origin = _clock_origin(fieldset, ds)
    if isinstance(origin, np.datetime64):
        return float((origin - origin.astype("datetime64[D]")) / np.timedelta64(1, "s"))
    if hasattr(origin, "hour"):                                       # cftime / datetime
        return float(origin.hour * 3600 + origin.minute * 60 + origin.second) + origin.microsecond * 1e-6
    if clock_mode:
        raise ValueError("[biology] daynight_mode = 'clock' needs a fieldset with dates on its time axis (hours UTC, "
                         "MERGE_SPEC v1.88 SN5)")
    return 0.0


def _sun_origin(fieldset, ds):
    """SN2: the clock origin as a value that whole days can be added to; ValueError if the time axis has no dates."""
    origin = _clock_origin(fieldset, ds)
    if isinstance(origin, np.datetime64):
        return origin.astype("datetime64[D]")
    if hasattr(origin, "year"):                                       # cftime / datetime (the file's own calendar)
        return origin
    raise ValueError("[biology] daynight_mode = 'astronomical' with vmax_m_per_s > 0 needs a fieldset with dates on its "
                     "time axis (UTC, MERGE_SPEC v1.88 SN2)")


def _sun_table_at(run: _KelpRun, t_end: float):
    """SN2: the SunTable of the UTC date of ``t_end``, built on the host when the date differs from the last one asked for
    (O(cells) once per date); None if B reads no table (clock mode, v_max = 0)."""
    if run.sun_origin is None:
        return None
    n = math.floor((t_end + run.bio_origin_s) / 86400.0)
    if run.sun is None or run.sun[0] != n:
        from parcels.gpu.bio import interfaces as bi

        if isinstance(run.sun_origin, np.datetime64):
            day = (run.sun_origin + np.timedelta64(n, "D")).item()
        else:
            d = run.sun_origin + datetime.timedelta(days=n)
            day = datetime.date(d.year, d.month, d.day)
        table = bi.sun_table(run.mesh, day, run.config.biology.sun_zenith_deg, n * 86400.0 - run.bio_origin_s)
        run.sun = (n, table)
    return run.sun[1]


def _prepare_biology(run: _KelpRun, fieldset):
    """The K3 checks and host constants of a biology set (before any allocation); sets ``run.bio_nsub``,
    ``run.bio_origin_s`` and, where B reads a sun table, ``run.sun_origin`` and the first table, and returns the
    BiologyConstants."""
    from parcels.gpu.bio import interfaces as bi

    settings = run.config.biology
    constants = bi.biology_constants(settings, run.dt)
    _check_temperature_file(settings, run)
    from parcels.gpu.bio._bio import t_axes_of

    t_axes_of(run.mesh)                                              # TS2: setup refuses a mesh without the axes
    run.bio_origin_s = _origin_offset_s(fieldset, run.ds, settings.daynight_mode == "clock")
    if constants.kz_mode == 1:
        _check_kz_file(settings, run)
    if constants.daynight_mode == 0 and constants.dz_max_m > 0.0:     # SN2: the table of the first step's date, at setup
        run.sun_origin = _sun_origin(fieldset, run.ds)
        _sun_table_at(run, run.t + run.dt)
    ny, nx = (int(a) for a in np.asarray(run.mesh.nlev).shape)
    if constants.kz_mode == 1:                                        # RW4: the counts come with each Kz record
        nsub = None
    elif constants.kz_constant > 0.0:                                 # RW4 sub-step counts, once
        nsub, capped = bi.kz_substeps(constants.kz_constant, run.mesh, constants.abs_dt_s, settings.kz_substep_c_curv,
                                      settings.kz_substep_c_jump, settings.kz_substep_max)
        if capped:
            logging.getLogger("parcels.kelp.run").warning(
                f"KELP biology: constant Kz: {capped} wet columns reached kz_substep_max = {settings.kz_substep_max} "
                f"(MERGE_SPEC v1.89 RW4)")
    else:                                                             # RW4 with Kc = 0: both limits +inf, n = 1
        nsub = np.ones((ny, nx), dtype=np.int32)
    run.bio_nsub = nsub
    return constants


def _attach_biology(run: _KelpRun, constants, columns=None) -> None:
    """``run.bio``: the host biology columns of ``run.soa.capacity`` slots, FREE, or the checkpoint's ``columns``."""
    from parcels.gpu.bio import _bio
    from parcels.gpu.bio import interfaces as bi

    bsoa = bi.allocate_biology_soa(run.soa.capacity, np.float32)
    if columns is not None:
        for name, values in columns.items():
            getattr(bsoa, name)[...] = values
    run.bio = _bio.BiologyRunState(run.config.biology, constants, bsoa)


def _free_biology(bsoa, slots: np.ndarray) -> None:
    """The FREE values of the biology columns (BS3) at ``slots`` (the slots swept FREE)."""
    for name in ("bio_stage", "bio_cause", "bio_age_steps", "bio_stage_steps", "bio_length", "bio_out_steps"):
        getattr(bsoa, name)[slots] = 0
    bsoa.bio_temperature[slots] = np.uint32(0x7FC00000).view(np.float32)


def _bio_scalars(run: _KelpRun, bracket, t: float, step_i: int):
    from parcels.gpu.bio import interfaces as bi

    return bi.bio_step_scalars(bracket, t, run.dt, step_i, run.bio.constants, run.bio.settings, run.bio_origin_s)


def _tracer(run: _KelpRun, idx: int):
    rec = run.tracers.get(idx)
    if rec is None:
        from parcels.gpu.bio import interfaces as bi

        st = run.bio.settings
        rec = run.tracers[idx] = bi.build_record_tracer(st.temperature_file, st.temperature_variable, idx, run.mesh)
    return rec


def _count_kz(bio, counts, n_capped: int) -> None:
    """BiologyCounts' Kz sums (KZ3, RW4): one loaded Kz record."""
    bio.n_kz_land += int(counts.n_land)
    bio.n_kz_negative += int(counts.n_negative)
    bio.n_kz_outside_valid += int(counts.n_outside_valid)
    bio.n_kz_capped_columns += int(n_capped)


def _kz_record(run: _KelpRun, idx: int):
    """KZ8: the KzRecord of record ``idx``, cached beside the tracers. ``build_kz_record`` logs its counts."""
    rec = run.kz_records.get(idx)
    if rec is None:
        from parcels.gpu.bio import interfaces as bi

        st = run.bio.settings
        rec = run.kz_records[idx] = bi.build_kz_record(st.kz_file, st.kz_variable, idx, run.mesh, run.bio.constants, st)
        _count_kz(run.bio, rec.counts, rec.n_capped)
    return rec


def _biology_cpu_step(run: _KelpRun, step_i: int, t: float, bracket, before: np.ndarray) -> None:
    """BS7: B for the slots ALIVE before and after the kinematic step, then the death record of the slots that left."""
    from parcels.gpu.bio import _bio
    from parcels.gpu.bio import interfaces as bi

    bio, soa = run.bio, run.soa
    for k in [k for k in run.tracers if k not in (bracket.idx_a, bracket.idx_b)]:
        del run.tracers[k]
    tracer_a, tracer_b = _tracer(run, bracket.idx_a), _tracer(run, bracket.idx_b)
    kz_a = kz_b = None
    if bio.constants.kz_mode == 1:
        for k in [k for k in run.kz_records if k not in (bracket.idx_a, bracket.idx_b)]:
            del run.kz_records[k]
        kz_a, kz_b = _kz_record(run, bracket.idx_a), _kz_record(run, bracket.idx_b)
    scalars = _bio_scalars(run, bracket, t, step_i)
    sun = _sun_table_at(run, scalars.t_end)
    after = soa.kelp_status.copy()
    slots = np.flatnonzero((before == KelpStatus.ALIVE) & (after == KelpStatus.ALIVE)).astype(np.int64)
    left = np.flatnonzero((before == KelpStatus.ALIVE) & (after == KelpStatus.OUTSIDE)).astype(np.int64)
    if slots.shape[0]:
        z, status, reason, n_fail = _bio.bio_apply_counted(
            run.step_mesh, bio.bsoa, slots, soa.particle_id[slots], soa.lon[slots], soa.lat[slots], soa.z[slots],
            soa.kelp_status[slots], soa.failure_reason[slots], tracer_a, tracer_b, kz_a, kz_b, run.bio_nsub, sun,
            bio.constants, scalars)
        soa.z[slots] = z
        soa.kelp_status[slots] = status
        soa.failure_reason[slots] = reason
        bio.n_nan_t_steps += n_fail
    if left.shape[0]:
        bi.bio_record_exit(bio.bsoa, left, before[left], after[left])


def _log_biology_counts(run: _KelpRun, pset, result) -> None:
    """TS4 (b): one INFO record at the end of every execute of a biology set (not at each output interval of it)."""
    from parcels._core.statuscodes import StatusCode

    over = run.exec_end is None or (run.exec_end - run.t) * run.time_dir <= 0.0
    if over or len(pset) == 0 or (isinstance(result, StatusCode) and result == StatusCode.StopAllExecution):
        logging.getLogger("parcels.kelp.run").info(f"KELP biology: bio_nan_t_steps={int(run.bio.n_nan_t_steps)}")


def _build_gpu(run: _KelpRun, host_step_mesh, capacity_request: int | None, constants=None):
    """DM4 / RD2: the plan (a refused plan raises before any allocation) and the device allocations of a GPU set; returns the
    ``_GpuSet``, not yet uploaded: ``run.soa`` is allocated with the plan's capacity, then ``_finish_gpu`` uploads it."""
    from parcels.gpu.cuda import _kernels
    from parcels.gpu.device import _device

    _kernels.bind_device_module(run.backend.device_module)                  # GB5: the step kernel is built over the backend's module
    return _device.setup_gpu_set(mesh=run.mesh, host_step_mesh=host_step_mesh, config=run.config, ds=run.ds,
                                 file_times=run.file_times, capacity_request=capacity_request, build_counts=run.build_counts,
                                 t_run_start=run.t_run_start, dt=run.dt, backend=run.backend,
                                 biology=None if constants is None else (constants, run.bio_nsub))


def _finish_gpu(run: _KelpRun, gpu) -> None:
    """Attach the built GPU set to the run, upload the host mirror and queue the plan's INFO line (AS3, once per set)."""
    from parcels.gpu.device import _device

    run.gpu = gpu
    run._host_step = run.step_mesh                    # the host step mesh the plan was made from (GB8)
    run.step_mesh = gpu.step_mesh
    run.pending_slots, run.pending_steps = _pending_from_mirror(run)
    if run.bio is not None:
        gpu.bsoa = run.bio.bsoa
        run.bio.refresh = gpu.refresh_biology
    gpu.upload_setup(run.soa)
    run.log_lines.append(_device.plan_info_line(gpu.plan))


def _pending_from_mirror(run: _KelpRun):
    """The PENDING slots of the host mirror with their release steps, ascending (the GPU path's activation list)."""
    soa = run.soa
    slots = np.flatnonzero(soa.slot_state == SlotState.PENDING).astype(np.int64)
    if slots.shape[0] == 0:
        return slots, np.empty(0, dtype=np.int64)
    steps = np.rint(_release_steps(soa, slots, run.t_run_start, run.dt)).astype(np.int64)
    order = np.argsort(steps, kind="stable")
    return slots[order], steps[order]


def _config_line(config, mesh_source: str, run: _KelpRun) -> str:
    """C6: the INFO line; ' lifetime_s=<value>' is appended only when the built-in lifetime is set (BL8)."""
    line = (f"KELP path: mesh_path={config.mesh_path} w_source={config.w_source.value} "
            f"w_surface={config.w_surface.value} on_exhausted={config.on_exhausted} mesh_source={mesh_source} "
            f"device={run.device} output_mode={run.output_mode}")
    if config.lifetime_s is not None:
        line += f" lifetime_s={config.lifetime_s}"
    if config.biology is not None:
        line += " biology=on"
    return line


def _setup(kernel, pset) -> _KelpRun:
    """K3: once per ParticleSet, at its first KELP-path execute. Reads the set, never changes it; the caller keeps the result
    as ``pset._kelp`` only after every refusal of the call has passed (MERGE_SPEC v1.39 O6 (1))."""
    from parcels.gpu import interfaces as gi
    from parcels.kelp.io import _io

    fieldset = kernel.fieldset
    run = _KelpRun()
    run.backend = _resolve_backend()                                          # K3 (1): the set's grid backend (GB3)
    grid, ds, lon, lat = _fieldset_nodes(fieldset)
    config, mesh_source, reason_line = _resolve_setup_config(ds, lon, lat, run.backend)
    run.device = _resolve_run_device()                                        # K3 (1), after the run config (DM5)
    run.output_mode = _resolve_output_mode(run.device)                        # K3 (1): AO2, read once

    # (2) mesh
    mesh, step_mesh = _check_mesh(config, mesh_source, ds, lon, lat, run.backend)

    # (3) seam statics
    d, H = _seam_depths(mesh)

    # (4) record times, s from record 0
    file_times = _record_times(fieldset, ds)

    if config.w_source is gi.WSource.FILE:
        _check_w_file(config, file_times, ds)

    # (5) dt
    dt = float(pset._data["dt"][0])
    if not np.isfinite(dt) or dt == 0.0 or dt != float(int(dt)):
        raise ValueError(f"dt must be a non-zero whole number of seconds on the KELP path (MERGE_SPEC v1.16 T3), got {dt!r}")
    run.dt = dt
    run.time_dir = 1.0 if dt > 0 else -1.0
    run.lookahead = int(math.floor(_io.RELEASE_LOOKAHEAD_S / abs(dt)))
    if config.lifetime_s is not None:                                        # BL2: K_T, once
        run.lifetime_k = lifetime_steps(config.lifetime_s, dt)

    # (8) release times, ids, the queue and the SoA, from the float64 positions of K8
    n = len(pset)
    pos64 = vars(pset).get("_pos64")
    if pos64 is None or pos64["x"].shape[0] != n:
        raise ValueError("the KELP path needs the float64 release positions kept by ParticleSet (MERGE_SPEC v1.24 K8)")
    t_rel = np.array(pset._data["t"], dtype=np.float64)
    if np.isnan(t_rel).any():
        raise ValueError("particle release times are not set")
    ids = np.asarray(pset._data["particle_id"], dtype=np.int64)
    if np.unique(ids).shape[0] != n:
        raise ValueError("particle ids are not unique")
    t_run_start = float(t_rel.min() if dt > 0 else t_rel.max())
    # (5a) R30: the step grid
    _io.check_step_grid(file_times, t_run_start, dt)
    # (7) release times on step boundaries (T5)
    steps = _exact_steps(t_rel, t_run_start, dt, ids)
    run.t_run_start = t_run_start
    run.t = t_run_start
    run.config, run.mesh_source = config, mesh_source
    run.mesh, run.step_mesh, run.d, run.H, run.ds, run.file_times = mesh, step_mesh, d, H, ds, file_times
    constants = None
    if config.biology is not None:                                           # BO5, TS1, BC1 (before any allocation)
        bad = [v.name for v in pset._pclass.variables if v.name.startswith("bio_")]
        if bad:
            raise ValueError(f"a particle class Variable named {bad[0]!r} is refused on a run with [biology]: names "
                             f"starting with 'bio_' are the biology output columns (MERGE_SPEC v1.91 BO5)")
        constants = _prepare_biology(run, fieldset)
    gpu = None
    if run.device == "cuda":                                                 # DM4: the plan decides the capacity (AS2)
        gpu = _build_gpu(run, step_mesh, None, constants)
        capacity = gpu.plan.capacity
    else:
        capacity = _io.resolve_capacity(n)                                   # SL5, read once here
    run.soa = allocate_soa(capacity)
    if constants is not None:
        _attach_biology(run, constants)
    run.queue = _sorted_queue(ids, np.asarray(pos64["x"], np.float64), np.asarray(pos64["y"], np.float64),
                              np.asarray(pos64["z"], np.float64), t_rel, steps)
    run.mark_queued(run.queue["id"], True)
    run.next_id = int(ids.max()) + 1 if n else 0

    if reason_line is not None:
        run.log_lines.append(reason_line)
    run.log_lines.append(_config_line(config, mesh_source, run))
    if gpu is not None:
        _finish_gpu(run, gpu)
    return run


def _resumed_run(fieldset, ck, config, mesh_source: str, path) -> _KelpRun:
    """The run state of a set resumed from a checkpoint (MERGE_SPEC v1.34 CK11 (3)-(5)); ``config`` carries the mesh in use.
    Rebuilds what CK8 lists (mesh, seam statics) and checks the fieldset; the record cache starts empty."""
    from parcels.gpu import interfaces as gi
    from parcels.kelp.io import _io

    run = _KelpRun()
    run.backend = _resolve_backend()                                          # GB3
    run.device = _resolve_run_device()                                        # read anew at resume (RD2)
    run.output_mode = _resolve_output_mode(run.device)                        # read anew at resume (AO2)
    grid, ds, lon, lat = _fieldset_nodes(fieldset)
    mesh, step_mesh = _check_mesh(config, mesh_source, ds, lon, lat, run.backend)
    d, H = _seam_depths(mesh)
    file_times = _record_times(fieldset, ds)
    if not _bits_equal(file_times, ck.file_times):
        raise ValueError(f"the fieldset's file_times {file_times.tolist()!r} differ from the checkpoint's "
                         f"{np.asarray(ck.file_times).tolist()!r} (MERGE_SPEC v1.34 CK11 (4), bit for bit)")
    c = ck.clock
    _io.check_step_grid(file_times, c.t_run_start, c.dt)
    if c.t != c.t_run_start + c.step_next * c.dt:
        raise ValueError(f"the checkpoint clock is inconsistent: t = {c.t!r} s but t_run_start + step_next * dt = "
                         f"{c.t_run_start + c.step_next * c.dt!r} s (MERGE_SPEC v1.34 CK4)")
    _io.check_forcing_identity(ck.meta, ds, config)                           # AC12 (CK11, after step (4))
    if config.w_source is gi.WSource.FILE:
        _check_w_file(config, file_times, ds)
    run.dt = float(c.dt)
    run.time_dir = 1.0 if c.dt > 0 else -1.0
    run.t_run_start, run.t = float(c.t_run_start), float(c.t)
    run.next_id, run.lookahead = int(c.next_id), int(c.lookahead_steps)
    s = ck.soa
    run.soa = KelpParticleSoA(**{f: np.array(getattr(s, f), copy=True) for f in KelpParticleSoA.__dataclass_fields__})
    q = ck.queue
    ids = np.array(q.particle_id, dtype=np.int64)
    steps = _exact_steps(np.asarray(q.t_release, dtype=np.float64), run.t_run_start, run.dt, ids)
    run.queue = {"id": ids, "lon": np.array(q.lon, dtype=np.float64), "lat": np.array(q.lat, dtype=np.float64),
                 "z": np.array(q.z, dtype=np.float64), "t": np.array(q.t_release, dtype=np.float64), "step": steps}
    run.config, run.mesh_source = config, mesh_source
    run.mesh, run.step_mesh, run.d, run.H, run.ds, run.file_times = mesh, step_mesh, d, H, ds, file_times
    run.rebuild_map()
    run.mark_queued(run.queue["id"], True)
    if config.lifetime_s is not None:                                         # BL7: the schedule is rebuilt from the stored items
        run.lifetime_k = lifetime_steps(config.lifetime_s, run.dt)
        _schedule_from_soa(run)
    constants = None
    if config.biology is not None:                                            # BS12: the columns byte for byte
        if ck.biology is None:
            raise ValueError("resume_from_checkpoint: the stored run config has [biology] but the checkpoint holds no "
                             "bio__ members (MERGE_SPEC v1.83 BS12)")
        constants = _prepare_biology(run, fieldset)
        _attach_biology(run, constants, ck.biology)
    gpu = None
    if run.device == "cuda":                                                  # RD2: plan with the stored capacity, no env read
        cap = int(run.soa.capacity)
        try:
            gpu = _build_gpu(run, step_mesh, cap, constants)
        except ValueError as exc:
            raise ValueError(f"{exc}; resume of a checkpoint with capacity {cap} on the 'cuda' device (MERGE_SPEC v1.54 RD2)") from exc
    run.log_lines.append(_config_line(config, mesh_source, run))
    run.log_lines.append(f"KELP path: resumed from checkpoint {os.fspath(path)} at step {c.step_next} device={run.device}")
    if gpu is not None:
        _finish_gpu(run, gpu)
    return run


def _check_w_file(config, file_times, ds) -> None:
    """FILE source: the W file's record times must equal the fieldset's, element by element (MERGE_SPEC v1.26 F3, v1.41 AU6)."""
    import xarray as xr

    if not os.path.exists(config.w_file):
        raise ValueError(f"w_file {config.w_file!r} does not exist")
    with xr.open_dataset(config.w_file, decode_times=True, mask_and_scale=False) as nc:
        if "vovecrtz" not in nc.variables:
            raise ValueError(f"w_file {config.w_file!r} has no variable vovecrtz")
        tdim = nc["vovecrtz"].dims[0]
        if tdim not in nc.variables:
            raise ValueError(f"w_file {config.w_file!r}: no time coordinate {tdim!r} (MERGE_SPEC v1.26 F3)")
        w_times = np.asarray(nc[tdim].values)
    f_times = np.asarray(ds["time"].values)
    if w_times.shape[0] != f_times.shape[0]:
        raise ValueError(f"w_file {config.w_file!r} has {w_times.shape[0]} records, the fieldset has {f_times.shape[0]}: the "
                         f"time axes must be equal (MERGE_SPEC v1.26 F3)")
    try:
        differ = np.flatnonzero(w_times != f_times)
    except Exception as exc:                                                           # noqa: BLE001
        raise ValueError(f"w_file {config.w_file!r}: the record times cannot be compared with the fieldset's "
                         f"({type(exc).__name__}: {exc}; MERGE_SPEC v1.26 F3)") from exc
    if differ.shape[0]:
        k = int(differ[0])
        raise ValueError(f"w_file {config.w_file!r}: the time axis differs from the fieldset's at record {k} "
                         f"({w_times[k]} vs {f_times[k]}; MERGE_SPEC v1.26 F3, v1.41 AU6)")


# ====================================================================================================== window / prepare
def _check_window(run: _KelpRun, endtime: float) -> int:
    """K3 (6): the window [run.t, endtime] is a whole number of steps and (stop mode) inside the records; returns the
    number of steps."""
    dt = run.dt
    n_steps_f = (endtime - run.t) / dt
    if not (n_steps_f >= 0 and n_steps_f == np.rint(n_steps_f)):
        raise ValueError(f"end time {endtime!r} s is not a whole number of steps of dt = {dt!r} s from t = {run.t!r} s "
                         f"(the KELP path never clips the last step, MERGE_SPEC v1.24 K3 (6))")
    if run.config.on_exhausted == "stop":
        lo, hi = run.file_times[0], run.file_times[-1]
        for tt in (run.t, endtime):
            if tt < lo - 1e-6 or tt > hi + 1e-6:
                raise ValueError(f"the run window [{run.t!r}, {endtime!r}] s lies outside the forcing records "
                                 f"[{lo!r}, {hi!r}] s (MERGE_SPEC v1.12 S13); refused before the first step")
    return int(n_steps_f)


def kelp_prepare(pset, kernel, start_time: float, end_time: float, runtime, sign_dt: int, outputdt):
    """Everything of ``ParticleSet.execute`` that must be settled before the initial write (MERGE_SPEC v1.39 O6 (1)):
    K3 on the first call of the set, the dt check, O12, the outputdt rule O6 (2) and the run-window checks K3 (6). Returns
    (start_time, end_time) of the call; on a set that has run, the call starts at the run clock."""
    from parcels._logger import logger

    names = {v.name for v in pset._pclass.variables}
    for nm in ("kelp_status", "failure_reason"):
        if nm in names:
            raise ValueError(f"a particle class Variable named {nm!r} is refused on the KELP path: the writer adds the "
                             f"output columns kelp_status and failure_reason itself (MERGE_SPEC v1.39 O12)")
    run = vars(pset).get("_kelp")
    fresh = run is None
    if fresh:
        run = _setup(kernel, pset)
    elif run.gpu is not None:
        run.gpu.check_thread()                        # CX3: a GPU set's later execute calls come from the thread that set it up
    dt = run.dt
    cur = float(pset._data["dt"][0])
    if run.bio is not None:                          # BS4: fixed dt for the set's life, before any step and output
        from parcels.gpu.bio import interfaces as bi

        bi.check_fixed_dt(dt, cur)
    if cur != dt:
        raise ValueError(f"dt changed from {dt!r} s to {cur!r} s between execute calls on the KELP path")
    if not fresh and start_time != run.t:
        start_time = run.t
        if runtime is not None:
            end_time = start_time + sign_dt * runtime
    if outputdt is not None and not (outputdt % abs(dt) == 0.0):
        raise ValueError(f"outputdt = {outputdt!r} s is not a whole multiple of abs(dt) = {abs(dt)!r} s on the KELP path "
                         f"(MERGE_SPEC v1.39 O6 (2)): a kernel call would end inside a step")
    _check_window(run, end_time)
    run.exec_end = end_time
    if fresh:
        pset._kelp = run
    if run.log_lines:                                # a fresh set, or a resumed set's first execute (CK11)
        for line in run.log_lines:
            logger.info(line)
        run.log_lines = []
    return start_time, end_time


def kelp_enqueue_added(pset, other) -> int:
    """``ParticleSet.add`` on a KELP-path set (MERGE_SPEC v1.33 SL6): validates the added particles (T5 on the run's grid, not
    before the run clock), puts them into the release queue and advances next_id. Returns the id offset (the high-water mark
    next_id before the call). Raises ValueError naming the ids, before anything changes."""
    run = pset._kelp
    offset = int(run.next_id)
    new_ids = np.asarray(other._data["particle_id"], dtype=np.int64) + offset
    t = np.asarray(other._data["t"], dtype=np.float64)
    pos = vars(other).get("_pos64")
    if pos is None:
        raise ValueError("ParticleSet.add on the KELP path needs the float64 release positions of the added set (K8)")
    rs = (t - run.t_run_start) / run.dt
    on_grid = rs == np.rint(rs)
    step_now = (run.t - run.t_run_start) / run.dt
    bad_grid = ~on_grid
    late = on_grid & (rs < step_now)
    if bad_grid.any():
        raise ValueError(f"ParticleSet.add on the KELP path: the release time of particle_id {new_ids[bad_grid][:10].tolist()} "
                         f"is not on the run's step grid (release_step = (t_release - t_run_start) / dt is not an integer; "
                         f"dt = {run.dt!r} s, MERGE_SPEC v1.33 SL6 (2), v1.16 T5)")
    if late.any():
        raise ValueError(f"ParticleSet.add on the KELP path: the release time of particle_id {new_ids[late][:10].tolist()} "
                         f"lies before the run clock t = {run.t!r} s (in the direction of the run; MERGE_SPEC v1.33 SL6 (2))")
    q = run.queue
    steps = rs.astype(np.int64)
    run.queue = _sorted_queue(
        np.concatenate((q["id"], new_ids)),
        np.concatenate((q["lon"], np.asarray(pos["x"], np.float64))),
        np.concatenate((q["lat"], np.asarray(pos["y"], np.float64))),
        np.concatenate((q["z"], np.asarray(pos["z"], np.float64))),
        np.concatenate((q["t"], t)),
        np.concatenate((q["step"], steps)))
    run.mark_queued(new_ids, True)
    run.next_id = max(run.next_id, int(new_ids.max()) + 1)
    return offset


# ====================================================================================================== the step loop
def _record(run: _KelpRun, idx: int):
    rec = run.cache.get(idx)
    if rec is None:
        rec = _build_record(run.ds, idx, run.mesh, run.config, run.d, run.H)
        run.cache[idx] = rec
        run.n_record_builds += 1
        run.build_counts[idx] = run.build_counts.get(idx, 0) + 1
    return rec


def _blend_record(a, b, alpha: float):
    """KELP's time blend (_blend / LazyLerpField): record a if |alpha| < 1e-12, record b if |alpha - 1| < 1e-12,
    else beta * a + alpha * b elementwise (beta = 1.0 - alpha; two multiplications and one addition)."""
    from parcels.gpu.step import interfaces as si
    if abs(alpha) < 1e-12:
        return a
    if abs(alpha - 1.0) < 1e-12:
        return b
    beta = 1.0 - alpha
    out = []
    for name in ("u", "v", "w"):
        x, y = getattr(a, name), getattr(b, name)
        r = beta * x
        r += alpha * y
        out.append(r)
    return si.RecordVelocity(a.record, out[0], out[1], out[2])


def _bits(a: np.ndarray) -> np.ndarray:
    a = np.ascontiguousarray(a)
    return a.view(np.dtype(f"u{a.dtype.itemsize}"))


def _release_write(run: _KelpRun, step_i: int):
    """K5 (0) / SL2-SL5: every queued particle with release_step - step_i <= L goes into a FREE slot, in queue order; the
    lazy sweep (SL4) first if the FREE slots do not suffice. Returns None if nothing was written, else (the slots written, their
    release steps, the slots swept FREE): the GPU path uploads exactly those (HD2 (ii))."""
    from parcels.kelp.io import _io

    q = run.queue
    if q["id"].shape[0] == 0:
        return
    bound = step_i + run.lookahead
    steps_q = q["step"]
    n_q = steps_q.shape[0]
    if int(steps_q[0]) > bound:                      # nothing due: the common step, O(1) (SB2 (3), the head of the queue)
        return
    m = 16                                           # gallop: the due entries are a prefix of the sorted queue
    while m < n_q and int(steps_q[m - 1]) <= bound:
        m *= 2
    k = int(np.searchsorted(steps_q[:min(m, n_q)], bound, side="right"))
    if k == 0:
        return
    soa = run.soa
    n_free = int(np.count_nonzero(soa.slot_state == SlotState.FREE))
    if n_free < k:
        n_retired = int(np.count_nonzero(soa.slot_state == SlotState.RETIRED))
        if n_free + n_retired < k:
            n_active = int(np.count_nonzero(soa.slot_state == SlotState.ACTIVE))
            n_pending = int(np.count_nonzero(soa.slot_state == SlotState.PENDING))
            raise ValueError(f"release write at step {step_i}: {k} particles due, {n_free} FREE slots ({n_retired} "
                             f"RETIRED, {n_active} ACTIVE, {n_pending} PENDING), capacity {soa.capacity}: the SoA is too "
                             f"small; raise PARCELS_KELP_CAPACITY (MERGE_SPEC v1.33 SL5; never a silent drop)")
        swept = _io.free_retired(soa)
    else:
        swept = np.empty(0, dtype=np.int64)
    slots = release_into_soa(soa, q["lon"][:k], q["lat"][:k], q["z"][:k], q["t"][:k], first_id=0)
    soa.particle_id[slots] = q["id"][:k]
    if run.bio is not None:                                                   # BS3 (swept), BS11 (released)
        from parcels.gpu.bio import interfaces as bi

        _free_biology(run.bio.bsoa, swept)
        bi.release_biology(run.bio.bsoa, slots, run.bio.settings)
    run._row_pending.append((np.array(q["id"][:k], dtype=np.int64), np.array(slots, dtype=np.int64)))
    rel_steps = np.array(steps_q[:k], dtype=np.int64)
    run.mark_queued(q["id"][:k], False)                                       # SB2 (2): popped from the queue
    run.queue = {key: v[k:] for key, v in q.items()}                          # views: no copy per release write (SB2 (3))
    run.rebuild_map()
    return slots, rel_steps, swept


def _one_step(run: _KelpRun, step_i: int) -> None:
    """K5 (0)-(4): release write, activation, record bracket, the KELP step in place, derived Parcels state."""
    soa, cfg = run.soa, run.config
    _release_write(run, step_i)
    if run.lifetime_k is None:
        activate_pending(soa, step_i, run.t_run_start, run.dt)
    else:                                                    # BL5: the schedule entries of the slots activated in this step
        pre = np.flatnonzero(soa.slot_state == SlotState.PENDING)
        activate_pending(soa, step_i, run.t_run_start, run.dt)
        due = pre[soa.slot_state[pre] == SlotState.ACTIVE]
        if due.shape[0]:
            r = np.rint((soa.t_release[due] - run.t_run_start) / run.dt).astype(np.int64)
            order = np.argsort(r, kind="stable")
            _schedule_activated(run, due[order], r[order])
    t = run.t_run_start + step_i * run.dt
    direction = 1 if run.dt > 0 else -1
    bracket = resolve_time_bracket(t, run.file_times, cfg.on_exhausted, direction)
    if bracket is None:
        raise ValueError(f"step {step_i} at t = {t!r} s lies outside the forcing records (MERGE_SPEC v1.12 S13)")
    payload = _payload_of(bracket, direction)
    needed = {bracket.idx_a, bracket.idx_b}
    for k in [k for k in run.cache if k not in needed]:
        del run.cache[k]
    rec_a = _record(run, bracket.idx_a)
    if bracket.idx_a == bracket.idx_b:
        vel, vel_next = rec_a, None
    else:
        rec_b = _record(run, bracket.idx_b)
        vel = _blend_record(rec_a, rec_b, _alpha(bracket))
        if payload.idx_vel_next == -1:
            vel_next = None
        else:
            vel_next = rec_b if payload.idx_vel_next == bracket.idx_b else rec_a
    # A RETIRED slot (user Delete, v1.30 U6) keeps its values and codes: the step evaluates every ALIVE slot, so
    # the retired ones are held at NOT_RELEASED (not evaluated) for the duration of the call and restored after.
    held = np.flatnonzero((soa.slot_state == SlotState.RETIRED) & (soa.kelp_status == KelpStatus.ALIVE))
    soa.kelp_status[held] = KelpStatus.NOT_RELEASED
    before = soa.kelp_status.copy()
    try:
        run.backend.cpu_step(soa.lon, soa.lat, soa.z, soa.kelp_status, soa.failure_reason, soa.elem, run.step_mesh,
                             vel, vel_next, payload.dt_to_next, abs(run.dt), run.time_dir)
    finally:
        soa.kelp_status[held] = KelpStatus.ALIVE
    if run.bio is not None:
        _biology_cpu_step(run, step_i, t, bracket, before)
    live =(soa.slot_state == SlotState.PENDING) | (soa.slot_state == SlotState.ACTIVE)
    soa.state[live] = derive_parcels_state(before[live], soa.kelp_status[live], soa.failure_reason[live])


def _one_step_gpu(run: _KelpRun, step_i: int) -> None:
    """K5 (0)-(4) on the GPU path (MERGE_SPEC v1.47 DM4, HD2): the release write, the sweep and the activation on the host mirror,
    each followed by the H2D of the touched slots; the time bracket and its scalars (the in-kernel blend, D-084); both bracket
    records resident (RT2, RT6); one launch of the fused step kernel on the compute stream. Nothing is downloaded."""
    gpu, soa, cfg = run.gpu, run.soa, run.config
    out = _release_write(run, step_i)
    if out is not None:
        slots, steps, swept = out
        sweep_only = np.setdiff1d(swept, slots)
        if sweep_only.shape[0]:
            gpu.h2d(soa, "sweep", sweep_only)
        gpu.h2d(soa, "release", slots)
        gpu.count_launch_list()
        run.pending_slots = np.concatenate((run.pending_slots, np.asarray(slots, dtype=np.int64)))
        run.pending_steps = np.concatenate((run.pending_steps, steps))
        if run.pending_steps.shape[0] > 1 and (np.diff(run.pending_steps) < 0).any():     # the queue order keeps it sorted
            order = np.argsort(run.pending_steps, kind="stable")
            run.pending_slots, run.pending_steps = run.pending_slots[order], run.pending_steps[order]
    n_due = int(np.searchsorted(run.pending_steps, step_i, side="right")) if run.pending_steps.shape[0] else 0
    if n_due:                                           # K5 (1) activation: PENDING -> ACTIVE, NOT_RELEASED -> ALIVE
        due, due_steps = run.pending_slots[:n_due], run.pending_steps[:n_due]
        run.pending_slots, run.pending_steps = run.pending_slots[n_due:], run.pending_steps[n_due:]
        soa.slot_state[due] = SlotState.ACTIVE
        soa.kelp_status[due] = KelpStatus.ALIVE
        gpu.h2d(soa, "activation", due, ["kelp_status", "slot_state"])
        _schedule_activated(run, due, due_steps)
    t = run.t_run_start + step_i * run.dt
    direction = 1 if run.dt > 0 else -1
    bracket = resolve_time_bracket(t, run.file_times, cfg.on_exhausted, direction)
    if bracket is None:
        raise ValueError(f"step {step_i} at t = {t!r} s lies outside the forcing records (MERGE_SPEC v1.12 S13)")
    payload = _payload_of(bracket, direction)
    scalars = gpu.ci.step_scalars(bracket, payload, abs(run.dt), run.time_dir)
    slot_a, slot_b = gpu.prepare_step(step_i, bracket.idx_a, bracket.idx_b)
    for counts, n_capped in gpu.take_kz_counts():          # the Kz records this step uses for the first time (file mode)
        _count_kz(run.bio, counts, n_capped)
    if run.bio is None:
        gpu.launch_step(step_i, slot_a, slot_b, scalars)
    else:                                              # option B: the step kernel, then the biology kernel (BS6)
        gpu.bio_launch.scalars = _bio_scalars(run, bracket, t, step_i)
        sun = _sun_table_at(run, gpu.bio_launch.scalars.t_end)
        if sun is not None and gpu.bio_launch.tables.sun_date != sun.date_utc:       # SN2: one upload per date, on the
            from parcels.gpu.cuda.bio import interfaces as gbi                       # step stream: after the last step's
                                                                                     # kernel, before this one's
            gbi.upload_sun_table(gpu.bio_launch.tables, sun, stream=gpu.compute)
        gpu.launch_step(step_i, slot_a, slot_b, scalars, bio_hook=gpu.bio_launch)
        run.bio.n_nan_t_steps += gpu.take_nan_count()


def _finish_plain_call(run: _KelpRun, pset, step0: int, n_done: int) -> None:
    """HD2 (vi) after the D2H of a GPU call without user kernels: K5 (5) for the last step of the call (the Parcels-visible x, y,
    z), the Parcels clock t += dt for every step a particle was ACTIVE (the CPU's per-step ``advance_parcels_t``, done in one
    pass) and the final state (K5 (9): EndofLoop for the live particles)."""
    from parcels._core.statuscodes import StatusCode

    soa, data = run.soa, pset._data
    ids = np.asarray(data["particle_id"])
    # The ACTIVE slots (O(capacity)) and their Parcels rows through the id -> row map: no pass over the set's rows (the queued
    # particles hold rows too), BL5 / SB1. Same rows, ascending, as scanning every row for an ACTIVE slot.
    sl_all = np.flatnonzero(soa.slot_state == SlotState.ACTIVE)
    if sl_all.shape[0] == 0:
        return
    m = run._row_of_id
    rows = None
    if m is not None and run._row_ids is ids and run._row_slots.shape[0] == ids.shape[0]:
        aid = soa.particle_id[sl_all]
        if int(aid.min()) >= 0 and int(aid.max()) < m.shape[0]:
            rows = m[aid]
            if (rows < 0).any():
                rows = None
    if rows is not None:
        order = np.argsort(rows, kind="stable")
        vis, sl = rows[order], sl_all[order]
    else:                                                                 # the row cache is stale: rebuilt by the scan
        slots = _row_slots(run, ids)
        have = slots >= 0
        act = np.zeros(ids.shape[0], dtype=bool)
        act[have] = soa.slot_state[slots[have]] == SlotState.ACTIVE
        vis = np.flatnonzero(act)
        if vis.shape[0] == 0:
            return
        sl = slots[vis]
    for name, src in (("x", soa.lon), ("y", soa.lat), ("z", soa.z)):
        data[name][vis] = src[sl]
    first = np.maximum(step0, np.rint((soa.t_release[sl] - run.t_run_start) / run.dt)).astype(np.int64)
    count = (step0 + n_done) - first                                      # steps in this call at which the slot was ACTIVE
    t_old = np.asarray(data["t"][vis], dtype=np.float64)
    dtv = np.asarray(data["dt"][vis], dtype=np.float64)
    exact = (np.all(t_old == np.rint(t_old)) and np.all(dtv == np.rint(dtv))
             and float(np.max(np.abs(t_old)) + np.max(np.abs(dtv)) * n_done) < 2.0 ** 52)
    if exact:                                                             # integer-valued: t + k dt equals k repeated additions
        data["t"][vis] = t_old + count * dtv
    else:                                                                 # the CPU's repeated float additions, by step count
        t_new = t_old.copy()
        for c in np.unique(count):
            sel = np.flatnonzero(count == c)
            for _ in range(int(c)):
                t_new[sel] = t_new[sel] + dtv[sel]
        data["t"][vis] = t_new
    data["state"][vis] = StatusCode.EndofLoop


def execute_kelp(kernel, pset, endtime: float):
    """``Kernel.execute`` of the KELP path (MERGE_SPEC v1.24 K3, K5, K6, v1.30, v1.33 SL11, SL12). On a GPU set (device "cuda") the
    reader thread of the prefetcher runs for the duration of the call (RT4), and the call ends with the D2H of HD2 (vi)."""
    run = vars(pset).get("_kelp")
    if run is None:                                  # Kernel.execute called without ParticleSet.execute
        run = _setup(kernel, pset)
        pset._kelp = run
    gpu = run.gpu
    if gpu is None:
        result = _execute_kelp(kernel, pset, endtime, run)
    else:
        gpu.begin_execute()                          # CX3: raises RuntimeError from a thread other than the set's
        try:
            result = _execute_kelp(kernel, pset, endtime, run)
        finally:
            gpu.end_execute()
    if run.bio is not None:
        _log_biology_counts(run, pset, result)
    return result


_USER_D2H_COLUMNS = ["lon", "lat", "z", "kelp_status", "failure_reason", "state"]       # HD2 (iv)


def _execute_kelp(kernel, pset, endtime: float, run):
    from parcels._core.kernel import ErrorsToThrow
    from parcels._core.statuscodes import StatusCode
    from parcels._core.warnings import FieldEvalWarning

    from parcels.gpu.stream import _stream

    soa, data = run.soa, pset._data
    gpu = run.gpu
    user_kernels = kernel._kernels[1:]
    dt = run.dt
    if float(data["dt"][0]) != dt:
        raise ValueError(f"dt changed from {dt!r} s to {float(data['dt'][0])!r} s between execute calls on the KELP path")

    # (6) window and whole steps
    n_steps = _check_window(run, endtime)

    data["state"][:] = StatusCode.Success
    step0 = int(round((run.t - run.t_run_start) / dt))
    plain_gpu = gpu is not None and not user_kernels       # HD2: no user kernel, so nothing on the host reads the device per step
    done = 0
    result = pset

    def advance_parcels_t(st):
        ids2 = np.asarray(data["particle_id"])
        slots2 = _row_slots(run, ids2)
        act2 = np.zeros(ids2.shape[0], dtype=bool)
        have2 = slots2 >= 0
        act2[have2] = soa.slot_state[slots2[have2]] == SlotState.ACTIVE
        upd = np.flatnonzero(act2 & ((st == StatusCode.Success) | (st == StatusCode.StopAllExecution)))
        data["t"][upd] += data["dt"][upd]
        return upd

    retired_ids: list = []                                                  # BL5: ids retired in this call, rows not yet removed
    n_retired = 0
    for n in range(n_steps):
        if len(pset) - n_retired == 0:
            break
        if run.out is not None:                                             # AO6: a failed write of the writer thread stops the run
            _stream.check_error(run)
        if gpu is not None:
            _one_step_gpu(run, step0 + n)
        else:
            _one_step(run, step0 + n)
        run.t = run.t_run_start + (step0 + n + 1) * dt
        done += 1
        ret = _retire_due(run, step0 + n) if run.lifetime_k is not None else None      # K5 (6a): the slots retiring in this step
        if plain_gpu:
            if ret is not None:                                             # BL4, BL5: mirror writes, then HD2 (vii)
                soa.slot_state[ret] = SlotState.RETIRED
                gpu.h2d(soa, "lifetime", ret, ["slot_state"])
                gpu.count_launch_list()
                retired_ids.append(np.array(soa.particle_id[ret], dtype=np.int64))
                n_retired += int(ret.shape[0])
            continue

        ids = np.asarray(data["particle_id"])
        slots = _row_slots(run, ids)
        have = slots >= 0
        act = np.zeros(ids.shape[0], dtype=bool)
        act[have] = soa.slot_state[slots[have]] == SlotState.ACTIVE
        vis = np.flatnonzero(act)                                           # live Parcels particles
        if vis.shape[0] == 0:
            continue
        sl = slots[vis]
        if gpu is not None:                                                     # HD2 (iv): the ACTIVE slots, before K5 (5)
            gpu.d2h(soa, "user_kernel", sl, _USER_D2H_COLUMNS)
        # (5) Parcels-visible arrays, by particle_id
        for name, src in (("x", soa.lon), ("y", soa.lat), ("z", soa.z)):
            data[name][vis] = src[sl]
        data["state"][vis] = soa.state[sl]
        if ret is not None:                                                 # (6a) as a kernel listed right after the KELP kernel (BL3, BL6)
            flag = np.zeros(soa.capacity, dtype=bool)
            flag[ret] = True
            data["state"][vis[flag[sl]]] = StatusCode.Delete
            if not user_kernels:                                            # with user kernels U6 below writes RETIRED for the Delete rows
                soa.slot_state[ret] = SlotState.RETIRED
        if user_kernels:
            t0, dt0 = data["t"][vis].copy(), data["dt"][vis].copy()
            written = {name: data[name][vis].copy() for name in ("x", "y", "z")}
            view = pset[_mask(len(pset), vis)]
            for f in user_kernels:                                              # (6)
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore", FieldEvalWarning)
                    f(view, kernel._fieldset)
                    # Repeat 20: the kernel that set it runs again for those particles only (SL12; stock semantics)
                    rep = np.flatnonzero(data["state"] == StatusCode.Repeat)
                    while rep.shape[0]:
                        f(pset[_mask(len(pset), rep)], kernel._fieldset)
                        rep = np.flatnonzero(data["state"] == StatusCode.Repeat)
            # t / dt are the run loop's (U5)
            bad = (_bits(data["t"][vis]) != _bits(t0)) | (_bits(data["dt"][vis]) != _bits(dt0))
            if bad.any():
                raise ValueError(f"a user kernel changed particles.t or particles.dt of particle ids "
                                 f"{ids[vis][bad].tolist()}; the clock is the run loop's on the KELP path "
                                 f"(MERGE_SPEC v1.30 U5)")
            deleted = data["state"][vis] == StatusCode.Delete
            keep = ~deleted
            # (7) U2: direct writes (bit for bit differences), U3: dx, dy, dz
            touched = np.zeros(vis.shape[0], dtype=bool)
            for name, arr in (("x", soa.lon), ("y", soa.lat), ("z", soa.z)):
                vis_now = data[name][vis]
                changed = (_bits(vis_now) != _bits(written[name])) & keep
                if changed.any():
                    arr[sl[changed]] = vis_now[changed].astype(np.float64)
                    touched |= changed
            for dname, arr in (("dx", soa.lon), ("dy", soa.lat), ("dz", soa.z)):
                if dname in data:
                    inc = np.asarray(data[dname][vis], dtype=np.float64)
                    nz = (inc != 0) & keep
                    if nz.any():
                        arr[sl[nz]] = arr[sl[nz]] + inc[nz]
                        touched |= nz
                    data[dname][vis] = 0
            for name, src in (("x", soa.lon), ("y", soa.lat), ("z", soa.z)):
                data[name][vis] = src[sl]
            if deleted.any():                                                   # U6
                soa.slot_state[sl[deleted]] = SlotState.RETIRED
            if gpu is not None:                                                 # HD2 (iv): exactly what v1.30 changed
                upload = touched | deleted
                if upload.any():
                    gpu.h2d(soa, "user_kernel", sl[upload], ["lon", "lat", "z"] + (["slot_state"] if deleted.any() else []))
                    if deleted.any():
                        gpu.count_launch_list()
        # StopExecution 40: a particle cannot fall behind the global clock (SL12)
        st = data["state"]
        stop40 = np.flatnonzero(st == StatusCode.StopExecution)
        if stop40.shape[0]:
            raise ValueError(f"a user kernel set StopExecution (40) for particle ids "
                             f"{np.asarray(data['particle_id'])[stop40][:10].tolist()} in step {step0 + n}: a particle cannot "
                             f"fall behind the global clock on the KELP path (MERGE_SPEC v1.33 SL12, v1.16 T1)")
        # (8) unhandled 51 / 60: stays OUTSIDE, frozen, no exception
        st[(st == StatusCode.ErrorInterpolation) | (st == StatusCode.ErrorOutOfBounds)] = StatusCode.Success
        # Delete: leave the Parcels set
        del_idx = np.flatnonzero(st == StatusCode.Delete)
        if del_idx.shape[0]:
            pset.remove_indices(del_idx)
            st = data["state"]
        if np.any(st == StatusCode.StopAllExecution):
            advance_parcels_t(st)
            result = StatusCode.StopAllExecution
            break
        for error_code, error_func in ErrorsToThrow.items():
            if np.any(st == error_code):
                inds = st == error_code
                if error_code == StatusCode.ErrorOutsideTimeInterval:
                    error_func(data["t"][inds])
                else:
                    error_func(data["z"][inds], data["y"][inds], data["x"][inds])
        # (9) Parcels' t += dt for the live particles in a normal state
        upd = advance_parcels_t(st)
        if n == n_steps - 1:
            st[upd] = StatusCode.EndofLoop
        else:
            st[:] = StatusCode.Success
    if gpu is not None:
        gpu.d2h(soa, "execute_return")                                          # HD2 (vi): every column of every slot
        if retired_ids:                                                         # BL5: one remove_indices pass for the call's retired rows
            pset.remove_indices(_rows_of_ids(run, data, np.concatenate(retired_ids)))
        if plain_gpu and done:
            _finish_plain_call(run, pset, step0, done)
    return result


def _rows_of_ids(run: _KelpRun, data, ids: np.ndarray) -> np.ndarray:
    """The ascending Parcels rows of the given particle ids (through the id -> row map of the row cache, O(len(ids)); O(rows)
    only when the cache has to be rebuilt)."""
    pid = np.asarray(data["particle_id"])
    _row_slots(run, pid)
    m = run._row_of_id
    if m is not None and ids.shape[0] and int(ids.min()) >= 0 and int(ids.max()) < m.shape[0]:
        rows = m[ids]
        if (rows >= 0).all():
            return np.sort(rows)
    return np.flatnonzero(np.isin(pid, ids))


def _mask(n: int, idx: np.ndarray) -> np.ndarray:
    m = np.zeros(n, dtype=bool)
    m[idx] = True
    return m


# ======================================================================================================== test access
def kelp_state(pset) -> KelpParticleSoA:
    """The live SoA of a ParticleSet that has run on the KELP path (MERGE_SPEC v1.24 K7)."""
    run = vars(pset).get("_kelp")
    if run is None:
        raise ValueError("this ParticleSet has not run on the KELP path (no KELP SoA yet)")
    if run.gpu is not None:                           # HD2 (v): D2H of every column of every slot into the host mirror
        run.gpu.d2h(run.soa, "state")
    return run.soa


def kelp_run_config(pset) -> KelpRunConfig:
    """The resolved run config of a ParticleSet that has run on the KELP path (MERGE_SPEC v1.25 C6)."""
    run = vars(pset).get("_kelp")
    if run is None:
        raise ValueError("this ParticleSet has not run on the KELP path (no resolved KELP run config yet)")
    return run.config
