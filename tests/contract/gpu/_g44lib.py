"""Helpers of the G4.4 files of the gpu suite (P4-T4e; MERGE_SPEC v1.49 DS1 / DS6 / DS7, v1.51 AS1-AS6, v1.60 GS1 / GS2, v1.62 BH6 / BH7, v1.63 CS1-CS3, v1.64 PB1).

RULES (as _gpulib): no assert / pytest.fail here (an AssertionError outside a test file is class "other"); helpers return data or lists of problems;
the test files assert. Fixtures and golden data are only READ.

Failure class on stubs: every test of the G4.4 / G4.5 files calls a contract function (a stub raising NotImplementedError in an interfaces.py)
BEFORE its first assertion, so a build-less run classifies "stub", never "assert". `require_build()` is that call for the tests that only read the
GS1 child's JSON.
"""
from __future__ import annotations

import functools
import importlib
import os

import numpy as np

import p2lib
import _gpulib as G

K = G.K
IDS_DS7 = ("particle_id", "lon", "lat", "z", "kelp_status", "failure_reason", "slot_state", "elem", "state", "launch_list")
BYTES_DS7 = {"particle_id": 8, "lon": 8, "lat": 8, "z": 8, "kelp_status": 1, "failure_reason": 1, "slot_state": 1, "elem": 4, "state": 4,
             "launch_list": 4}
RESERVED = {"output_staging": 68, "biology": 24}


@functools.cache
def shape() -> tuple[int, int, int]:
    """(K, ny, nx) of the Peru W10 records (50, 390, 373)."""
    ny, nx = p2lib.get_mesh().area.shape
    return (K, int(ny), int(nx))


def kny() -> int:
    k, ny, nx = shape()
    return k * ny * nx


def plan(request=2_500_000, tracers=(), static=None, source="CONTINUITY", budget=None, device_free=None, env_capacity=None):
    """plan_device_memory of the Peru record shape (dry unless device_free is given); PARCELS_KELP_CAPACITY is `env_capacity` (None: unset)."""
    import parcels.gpu.device.interfaces as di
    kw = {"tracers": tuple(tracers)}
    if budget is not None:
        kw["budget"] = budget
    if device_free is not None:
        kw["device_free"] = device_free
    with G.env_vars(**{G.CAPACITY_ENV: env_capacity}):
        return di.plan_device_memory(request, shape(), {} if static is None else static, G.wsource(source), **kw)


def require_build() -> str:
    """resolve_device of an environment naming "cuda": a stub on a build-less tree (NotImplementedError from the interfaces file), "cuda" on a build."""
    import parcels.gpu.device.interfaces as di
    return di.resolve_device({di.DEVICE_ENV: "cuda"})


def gs1_data(gs1_result: dict):
    """(json or None, message): require_build() first (stub class), then the child's JSON if the child ran."""
    require_build()
    msg = (f"GS1 child failed (rc {gs1_result.get('returncode')}); stderr tail:\n{gs1_result.get('stderr_tail', '')[-1500:]}"
           if not gs1_result.get("ok") else "")
    return gs1_result.get("json"), msg


def impl_module(name: str):
    """The implementation module of the device package (its constants are not bound into the interfaces file); an import error on a build-less tree."""
    return importlib.import_module(name)


def find_table(mod, keys):
    """(attribute name, dict) of the first module-level dict whose keys include all of `keys` (the plan's byte table / reservation table), else None."""
    for name, val in sorted(vars(mod).items()):
        if isinstance(val, dict) and set(keys) <= set(val):
            return name, val
    return None


def find_int_constant(mod, token: str, value: int):
    """(attribute name, value) of the first module-level int named with `token` (upper case) whose value is `value`, else None."""
    for name, val in sorted(vars(mod).items()):
        if isinstance(val, int) and not isinstance(val, bool) and token in name.upper() and val == value:
            return name, val
    return None


def digits(text: str) -> str:
    """The message with thousands separators removed (so '107,500,000' and '107500000' both contain '107500000')."""
    return str(text).replace(",", "").replace("_", "").replace(" ", "")


def compare_bits(a: dict, b: dict, cols) -> dict:
    """{column: first differing slot indices} between two dicts of host columns (float64 by uint64 view; NaN by bit pattern)."""
    out = {}
    for c in cols:
        x, y = np.ascontiguousarray(a[c]), np.ascontiguousarray(b[c])
        if x.shape != y.shape or x.dtype != y.dtype:
            out[c] = ["shape / dtype"]
            continue
        d = x.view(np.uint8).reshape(len(x), -1) != y.view(np.uint8).reshape(len(y), -1)
        d = d.any(axis=1)
        if d.any():
            out[c] = np.nonzero(d)[0][:5].tolist()
    return out


SOA_COLS = ("particle_id", "lon", "lat", "z", "kelp_status", "failure_reason", "slot_state", "elem", "state")


def planted_host_soa(capacity: int, seed: int):
    """A host KelpParticleSoA of `capacity` slots whose every column holds pseudo-random values in every slot; the float64 columns are random uint64 bit patterns
    (so NaN payloads, +-inf, denormals, -0.0 and ordinary numbers occur), with the special values planted at the first slots of lon / lat / z. slot_state takes
    the four SlotState values."""
    import parcels.kelp.run.interfaces as ri
    rng = np.random.default_rng(seed)
    soa = ri.allocate_soa(capacity)
    for c in ("lon", "lat", "z"):
        getattr(soa, c).view(np.uint64)[:] = rng.integers(0, 2**64, capacity, dtype=np.uint64)
    special = np.array([np.nan, -0.0, 0.0, np.inf, -np.inf, 5e-324, -5e-324, 2.2250738585072009e-308, np.finfo(np.float64).max, 1.0e-310])
    noise_nan = np.uint64(0x7FF8000000000001).view(np.float64)         # a quiet NaN with a payload
    for c, shift in (("lon", 0), ("lat", 3), ("z", 6)):
        col = getattr(soa, c)
        for i, v in enumerate(special):
            col[(i + shift) % capacity] = v
        col[(11 + shift) % capacity] = noise_nan
    soa.particle_id[:] = rng.integers(-1, 2**62, capacity, dtype=np.int64)
    soa.kelp_status[:] = rng.integers(-128, 128, capacity, dtype=np.int64).astype(np.int8)
    soa.failure_reason[:] = rng.integers(-128, 128, capacity, dtype=np.int64).astype(np.int8)
    soa.slot_state[:] = rng.integers(0, 4, capacity, dtype=np.int64).astype(np.uint8)
    soa.elem[:] = rng.integers(-1, 2**31 - 1, capacity, dtype=np.int64).astype(np.int32)
    soa.state[:] = rng.integers(-(2**31), 2**31 - 1, capacity, dtype=np.int64).astype(np.int32)
    soa.t_release[:] = rng.random(capacity)
    return soa


def host_cols(soa) -> dict:
    return {c: np.array(getattr(soa, c)) for c in SOA_COLS}


def sentinel_host_soa(capacity: int, fill_float: float = 7.0):
    """A host SoA whose every column holds a sentinel (the 'untouched' value of subset-copy tests)."""
    import parcels.kelp.run.interfaces as ri
    soa = ri.allocate_soa(capacity)
    soa.lon[:] = fill_float
    soa.lat[:] = fill_float
    soa.z[:] = fill_float
    soa.particle_id[:] = 99
    soa.kelp_status[:] = 1
    soa.failure_reason[:] = 2
    soa.slot_state[:] = 2
    soa.elem[:] = 5
    soa.state[:] = 6
    return soa
