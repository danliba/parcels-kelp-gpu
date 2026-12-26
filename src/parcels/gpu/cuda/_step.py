"""Implementation module of ``parcels.gpu.cuda.interfaces`` (MERGE_SPEC v1.47 DM1-DM6, v1.48 FK1-FK11).

Defines every name of ``_CONTRACT_NAMES``. This module may import numba.cuda at module level but creates no CUDA
context at import (v1.53 CX2): no eager compilation, no device query, no allocation at module level. It never imports
its own interfaces module (DM6); ``RecordVelocity`` and ``StepMesh`` are the CPU-bound classes of
``parcels.gpu.step.interfaces`` (v1.27 rule 4, DM2).

Split of the BUILD work (D-130): P4-B2a (this part) owns the step kernel, the parity API, StepScalars, the math-mode
probes and the scan machinery; names owned by P4-B2b / P4-B2c raise NotImplementedError naming the part.
"""
from __future__ import annotations

import importlib
from dataclasses import dataclass
from typing import Mapping, Sequence

import numpy as np

from parcels.gpu.step.interfaces import RecordVelocity, StepMesh  # noqa: F401  (DM2: the CPU-bound classes)

from . import _kernels as _K
from . import _ledger
from . import _parity as _P
from . import _rngdev as _RD
from . import _wdev as _WD

DevArray = object
CudaStream = object
CudaEvent = object


# ============================================================================ the five step names (DM2), P4-B2a

def build_step_mesh(mesh):
    """The CPU build_step_mesh plus one bit-for-bit upload of every static the kernels read (DM2, FK5)."""
    return _P.build_step_mesh(mesh)


def find_elements(mesh, lon, lat):
    """Containing element of each point on the device (DM2, FK6); -1 for no element or a non-finite point."""
    return _P.find_elements(mesh, lon, lat)


def kelp_rk4_step(lon, lat, z, kelp_status, failure_reason, elem, mesh, vel, vel_next, dt_to_next, dt, time_dir):
    """One RK4 step on the GPU with the CPU's parity-API semantics (DM2; FK1-FK3, FK6-FK11), in place."""
    return _P.kelp_rk4_step(lon, lat, z, kelp_status, failure_reason, elem, mesh, vel, vel_next, dt_to_next, dt,
                            time_dir)


# ============================================================================ W and RNG twins (DM3), P4-B2b

def w_from_continuity(flux_u, flux_v, area, nlev):
    """Continuity W on the device, one thread per column (DM3; v1.5 W2, W9; M5, M6); see ``_wdev``."""
    return _WD.w_from_continuity(flux_u, flux_v, area, nlev)


def surface_fix(w, d, H, nlev):
    """The FIXW surface fix on the device (DM3; v1.5 W5, W6, W9); returns (w_fixed, correction); see ``_wdev``."""
    return _WD.surface_fix(w, d, H, nlev)


def w_at_seam(w_cont, w_file_up, source, surface, d, H, nlev):
    """The seam W on the device for every WSource x WSurface (DM3; v1.5 W1, W3, W9, W11); see ``_wdev``."""
    return _WD.w_at_seam(w_cont, w_file_up, source, surface, d, H, nlev)


def rng_hash(keys):
    """KELP's keyed SplitMix64 chain on the device, one thread per key tuple (DM3; RG1, RG3); see ``_rngdev``."""
    return _RD.rng_hash(keys)


def rng_uniforms(h):
    """The two exact uniforms of each hash on the device (DM3; v1.15 G3); see ``_rngdev``."""
    return _RD.rng_uniforms(h)


def rng_normals(h):
    """Box-Muller normals of each hash on the device (DM3; RG4); see ``_rngdev``."""
    return _RD.rng_normals(h)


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
    """FK4 host scalars with the CPU's Python float expressions (_alpha, _blend_record, _payload_of, _stage_vels)."""
    try:
        dt_f = float(dt)
        td = float(time_dir)
    except (TypeError, ValueError):
        raise ValueError(f"step_scalars: dt and time_dir must be numbers, got {dt!r}, {time_dir!r}") from None
    if not (np.isfinite(dt_f) and dt_f > 0.0 and dt_f == np.floor(dt_f)):
        raise ValueError(f"step_scalars: dt must be a positive integer number of seconds (v1.16 T3), got {dt!r}")
    if td not in (1.0, -1.0):
        raise ValueError(f"step_scalars: time_dir must be +1.0 or -1.0, got {time_dir!r}")
    if int(payload.idx_vel) != int(bracket.idx_a):
        raise ValueError(f"step_scalars: payload.idx_vel {payload.idx_vel} != bracket.idx_a {bracket.idx_a}")
    # _alpha: (t_wrapped - t_a) / (t_b - t_a), 0.0 if t_b <= t_a
    interval = bracket.t_b - bracket.t_a
    alpha = (bracket.t_wrapped - bracket.t_a) / interval if interval > 0 else 0.0
    # _blend_record's selection
    if bracket.idx_a == bracket.idx_b or abs(alpha) < 1e-12:
        outer = 0
    elif abs(alpha - 1.0) < 1e-12:
        outer = 1
    else:
        outer = 2
    nxt = int(payload.idx_vel_next)
    steady = nxt == -1
    dtn = 0.0 if steady else payload.dt_to_next
    modes, sal, sbe = _P.stage_scalars(not steady, dtn, dt_f)
    return StepScalars(idx_a=bracket.idx_a, idx_b=bracket.idx_b, alpha=alpha, beta=1.0 - alpha, outer_mode=outer,
                       next_record=nxt, dt_to_next=dtn, stage_alpha=sal, stage_beta=sbe, stage_mode=modes, dt=dt_f,
                       time_dir=td)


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
    """A DeviceSoA of capacity FREE slots, one ledger allocation per column (DS1, AS4); body in _devrun (P4-B2c)."""
    from . import _devrun
    return _devrun.allocate_device_soa(capacity)


def soa_to_device(dsoa, soa, slots=None, columns=None):
    """Host mirror -> device columns bit for bit; launch list on a membership change (DS3, DS6); P4-B2c."""
    from . import _devrun
    return _devrun.soa_to_device(dsoa, soa, slots, columns)


def soa_to_host(dsoa, soa, slots=None, columns=None):
    """Device columns -> host mirror bit for bit (DS6); P4-B2c."""
    from . import _devrun
    return _devrun.soa_to_host(dsoa, soa, slots, columns)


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
    """The device record ring (RT1) and the FILE W staging array, ledger tag "ring"; P4-B2c."""
    from . import _devrun
    return _devrun.allocate_record_slots(depth, K, ny, nx, file_w)


def load_record(slot, record, u, v, mesh, source, surface, stream, w_file_up=None, w_staging=None):
    """One record into a ring slot on the copy stream (RT5, RT9); returns the event after the H2D copies; P4-B2c."""
    from . import _devrun
    return _devrun.load_record(slot, record, u, v, mesh, source, surface, stream, w_file_up, w_staging)


def device_step(dsoa, mesh, slot_a, slot_b, scalars, stream=None, diagnostics=None, block_size=None,
                max_chunk=None, timings=None, bio_hook=None):
    """One RK4 step of the listed slots with the in-kernel time blend (FK1-FK4, DS3, RT5); P4-B2c."""
    from . import _devrun
    return _devrun.device_step(dsoa, mesh, slot_a, slot_b, scalars, stream, diagnostics, block_size, max_chunk,
                               timings, bio_hook)


# ============================================================================ measurement and proof

@dataclass(frozen=True)
class DeviceMemoryUsage:
    """A snapshot of the device allocation ledger (AS4 (1)); see the interfaces docstring."""

    current_bytes: int
    peak_bytes: int
    by_tag: Mapping[str, int]
    n_live: int


def device_memory_usage():
    """The ledger snapshot of this process (AS4 (1)); no CUDA call; P4-B2c."""
    from . import _devrun
    return _devrun.device_memory_usage()


def device_alloc(shape, dtype, tag):
    """The ledger's allocation function (AS4 (1), PB1); P4-B2c."""
    from . import _devrun
    return _devrun.device_alloc(shape, dtype, tag)


def _kernel_dispatchers():
    from . import _probes

    out = {k.name: k.py_func for k in device_kernels()}
    out["_math_probe_kernel"] = _probes._math_probe_kernel
    return out


def kernel_overload_count(name):
    """len(dispatcher.overloads) of a kernel of device_kernels() or the probe kernel (PB2); no CUDA call."""
    d = _kernel_dispatchers().get(name)
    if d is None:
        raise ValueError(f"kernel_overload_count: unknown kernel {name!r}")
    return len(d.overloads)


def math_mode_probes():
    """{name: (cpu_bits, gpu_bits)} of the math-mode probes (FK10, FK7; M2, M3); "report_m2_plain" is reported only."""
    from . import _probes

    return _probes.run_probes()


@dataclass(frozen=True)
class KernelInfo:
    """One parity-path kernel for the G4.3 static check (FK11 (1))."""

    name: str
    py_func: object
    signatures: tuple


def device_kernels():
    """Every parity-path kernel with the argument type signatures it is launched with (FK11 (1)). The W, RNG and SoA
    kernels are added by P4-B2b / P4-B2c. Lists only; compiles nothing, creates no context (CX2)."""
    from .bio import _biodev as _BD     # the biology kernels (P6-B12a2); imported here, not at module level

    nemo = _K.device_module()           # the grid device module bound by the registry (GB5; default _nemo)
    return (
        KernelInfo(name="_kelp_step_kernel", py_func=_K.step_kernel(nemo),
                   signatures=(_K.step_kernel_signature("float32", nemo), _K.step_kernel_signature("float64", nemo))),
        KernelInfo(name="_find_elements_kernel", py_func=nemo._find_elements_kernel,
                   signatures=(nemo.find_kernel_signature(),)),
    ) + _module_kernels(nemo) + _module_kernels(_RD) + _module_kernels(_BD)


def _module_kernels(mod):
    """KernelInfo of every kernel of a device module that exposes ``kernel_signatures()`` and ``scan_twin_ptx``
    (the grid device module's W kernels, GB5; ``_rngdev``)."""
    return tuple(KernelInfo(name=name, py_func=getattr(mod, name), signatures=sigs)
                 for name, sigs in mod.kernel_signatures().items())


def compile_scan_twin(name, signature):
    """PTX of the scan twin of kernel ``name`` for ``signature`` (FK11 (1), OPEN-52 (a)); ValueError if unlisted."""
    for k in device_kernels():
        if k.name == name:
            if not any(_same_signature(signature, s) for s in k.signatures):
                raise ValueError(f"compile_scan_twin: {signature!r} is not a listed signature of {name}")
            mod = importlib.import_module(getattr(k.py_func, "py_func", k.py_func).__module__)
            return mod.scan_twin_ptx(name, signature)   # each kernel module rebuilds its own twin (FK11 (1))
    raise ValueError(f"compile_scan_twin: {name!r} is not listed by device_kernels()")


def _same_signature(a, b):
    try:
        return tuple(a) == tuple(b)
    except TypeError:
        return False
