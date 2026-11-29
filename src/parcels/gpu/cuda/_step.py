"""Implementation module of ``parcels.gpu.cuda.interfaces`` (MERGE_SPEC v1.47 DM1-DM6, v1.48 FK1-FK11).

Defines every name of ``_CONTRACT_NAMES``. This module may import numba.cuda at module level but creates no CUDA
context at import (v1.53 CX2): no eager compilation, no device query, no allocation at module level. It never imports
its own interfaces module (DM6); ``RecordVelocity`` and ``StepMesh`` are the CPU-bound classes of
``parcels.gpu.step.interfaces`` (v1.27 rule 4, DM2).

Split of the BUILD work (D-130): P4-B2a (this part) owns the step kernel, the parity API, StepScalars, the math-mode
probes and the scan machinery; names owned by P4-B2b / P4-B2c raise NotImplementedError naming the part.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Sequence

import numpy as np

from parcels.gpu.step.interfaces import RecordVelocity, StepMesh  # noqa: F401  (DM2: the CPU-bound classes)

from . import _ledger

DevArray = object
CudaStream = object
CudaEvent = object


# ============================================================================ the five step names (DM2), P4-B2a

def build_step_mesh(mesh):
    raise NotImplementedError("P4-B2a")


def find_elements(mesh, lon, lat):
    raise NotImplementedError("P4-B2a")


def kelp_rk4_step(lon, lat, z, kelp_status, failure_reason, elem, mesh, vel, vel_next, dt_to_next, dt, time_dir):
    raise NotImplementedError("P4-B2a")


# ============================================================================ W and RNG twins (DM3), P4-B2b

def w_from_continuity(flux_u, flux_v, area, nlev):
    raise NotImplementedError("P4-B2b")


def surface_fix(w, d, H, nlev):
    raise NotImplementedError("P4-B2b")


def w_at_seam(w_cont, w_file_up, source, surface, d, H, nlev):
    raise NotImplementedError("P4-B2b")


def rng_hash(keys):
    raise NotImplementedError("P4-B2b")


def rng_uniforms(h):
    raise NotImplementedError("P4-B2b")


def rng_normals(h):
    raise NotImplementedError("P4-B2b")


# ============================================================================ device run API (DM4)

@dataclass(frozen=True)
class StepScalars:
    """Per-step host scalars of the in-kernel time interpolation (FK4); see the interfaces docstring."""

    idx_a: int
    idx_b: int
    alpha: float
    beta: float
    outer_mode: int
    next_record: int
    dt_to_next: float
    stage_alpha: tuple
    stage_beta: tuple
    stage_mode: tuple
    dt: float
    time_dir: float


def step_scalars(bracket, payload, dt, time_dir):
    raise NotImplementedError("P4-B2a")


@dataclass
class DeviceSoA:
    """The device particle columns (DS1-DS3); see the interfaces docstring. Owned by P4-B2c."""

    particle_id: DevArray
    lon: DevArray
    lat: DevArray
    z: DevArray
    kelp_status: DevArray
    failure_reason: DevArray
    slot_state: DevArray
    elem: DevArray
    state: DevArray
    launch_list: DevArray
    n_list: int = 0

    @property
    def capacity(self) -> int:
        return int(self.lon.shape[0])


def allocate_device_soa(capacity):
    raise NotImplementedError("P4-B2c")


def soa_to_device(dsoa, soa, slots=None, columns=None):
    raise NotImplementedError("P4-B2c")


def soa_to_host(dsoa, soa, slots=None, columns=None):
    raise NotImplementedError("P4-B2c")


@dataclass
class DeviceRecordSlot:
    """One slot of the device record ring (RT1, RT2); see the interfaces docstring. Owned by P4-B2c."""

    record: int
    u: DevArray
    v: DevArray
    w: DevArray
    ready: CudaEvent
    released: CudaEvent
    temp: DevArray | None = None
    salt: DevArray | None = None


def allocate_record_slots(depth, K, ny, nx, file_w=False):
    raise NotImplementedError("P4-B2c")


def load_record(slot, record, u, v, mesh, source, surface, stream, w_file_up=None, w_staging=None):
    raise NotImplementedError("P4-B2c")


def device_step(dsoa, mesh, slot_a, slot_b, scalars, stream=None, diagnostics=None, block_size=None,
                max_chunk=None, timings=None, bio_hook=None):
    raise NotImplementedError("P4-B2c")


# ============================================================================ measurement and proof

@dataclass(frozen=True)
class DeviceMemoryUsage:
    """A snapshot of the device allocation ledger (AS4 (1)); see the interfaces docstring."""

    current_bytes: int
    peak_bytes: int
    by_tag: Mapping[str, int]
    n_live: int


def device_memory_usage():
    raise NotImplementedError("P4-B2c")


def device_alloc(shape, dtype, tag):
    raise NotImplementedError("P4-B2c")


def kernel_overload_count(name):
    raise NotImplementedError("P4-B2a")


def math_mode_probes():
    raise NotImplementedError("P4-B2a")


@dataclass(frozen=True)
class KernelInfo:
    """One parity-path kernel for the G4.3 static check (FK11 (1))."""

    name: str
    py_func: object
    signatures: tuple


def device_kernels():
    raise NotImplementedError("P4-B2a")


def compile_scan_twin(name, signature):
    raise NotImplementedError("P4-B2a")
