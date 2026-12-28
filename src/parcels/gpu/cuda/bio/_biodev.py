# ruff: noqa: F821
"""KELP-path larval biology on the GPU: the implementation module of ``parcels.gpu.cuda.bio.interfaces``
(MERGE_SPEC v1.8 "Implementation modules and binding", v1.27; Phase 6 rows v1.82-v1.91, v1.95, v1.98; BUILD tasks 1 and 2,
P6-B12a).

The biology function B has ONE source, ``parcels.gpu.bio._bcore`` (plain Python), shared with its CPU twin
(``parcels.gpu.bio._bio``, ``@njit(cache=True)``). Here the same code objects are compiled with
``cuda.jit(device=True, fastmath=False, lto=False, cache=True)`` over globals whose float64 operations are the FK10 ``_rn``
helpers (one IEEE operation each, never contracted into an FMA), so the order and rounding of every operation is the
CPU's (MB1, MB5). No library transcendental: the one exponential is B's ``bio_exp``, built from the helpers (MB4);
``fabs`` and ``fmod`` are the two exact libdevice functions the contract allows; the one float64 -> float32 conversion is ``bio_temperature = float32(T)`` (``cvt.rn.f32.f64``, MB3).

Kernels built here (listed by ``kernel_signatures()`` for ``device_kernels()`` and scanned, MB1, MB2):
- ``_kelp_bio_kernel``: the biology kernel of BS6 (option B, D-291 P1), launched by ``device_step`` right after the
  UNCHANGED production step kernel on the same stream and launch list: per listed slot B (ALIVE and not RETIRED), the
  death record in its invariant form (OUTSIDE and 1 <= bio_stage <= 3 -> stage 0, cause 3), the test capture (VG7) and
  ``derive_parcels_state`` of B's slots (with the DEAD rows of BS5);
- ``_bio_sample_kernel``, ``_bio_apply_kernel``, ``_bio_exit_kernel``: the test kernels behind the GPU twins.
They are built lazily (``__getattr__``) over the grid device module bound in ``_kernels``; importing this module
compiles nothing and creates no CUDA context (v1.53 CX2).

Run path hook for the integration part (P6-B12b): ``device_step`` with a ``BiologyLaunch`` as ``bio_hook`` launches
``bio_kernel()`` with ``bio_kernel_args(launch, dev, tables, slot_a, slot_b, dsoa)`` through ``_parity.launch_step``
(the same launch list, chunks and stream as the step kernel).
"""
from __future__ import annotations

import hashlib
import sys
import types
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from numba import cuda
from numba import float32
from numba import uint64 as M_U64
from numba.cuda import libdevice

from parcels.gpu.bio import _bcore
from parcels.gpu.bio import _bio as _B

from .. import _context
from .. import _kernels as _K
from .. import _ledger
from .. import _parity as _P
from .. import _rn
from .. import _rngdev as _R
from .. import _twin

add, sub, mul, div, sqrt = _rn.add, _rn.sub, _rn.mul, _rn.div, _rn.sqrt

LEDGER_TAG_BIOLOGY: str = "biology"
LEDGER_TAG_PROBE: str = "probe"
LEDGER_TAG_KZ: str = "ring"

F64 = np.ndarray
I8 = np.ndarray
I32 = np.ndarray
I64 = np.ndarray

_COLUMNS = ("bio_stage", "bio_cause", "bio_age_steps", "bio_stage_steps", "bio_length", "bio_out_steps",
            "bio_temperature")
_DTYPES = {"bio_stage": np.int8, "bio_cause": np.int8, "bio_age_steps": np.int32, "bio_stage_steps": np.int32,
           "bio_length": np.float64, "bio_out_steps": np.uint16, "bio_temperature": np.float32}
_NAN32 = _B._NAN32

# the constants of B's source (``_bcore``) that the device build and the scan twin read as globals
_CONSTANTS = {k: getattr(_bcore, k) for k in ("DEAD", "CAUSE_LETHAL", "CAUSE_BEACHED", "NAN64", "NAN32", "RW_C_R", "COMP_RW",
                                              "INV_LN2", "LN2_HI", "LN2_LO", *(f"EXP_C{k}" for k in range(14)))}


# ============================================================================================= device helpers of B
@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def fabs(a):
    """abs of a float64 (exact): libdevice ``__nv_fabs``."""
    return libdevice.fabs(a)


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def fmod(a, b):
    """C fmod of two float64 (exact): libdevice ``__nv_fmod`` called directly (MB4, D-291 P2), not ``math.fmod`` and not
    the ``_mathfn`` wrapper; the scan twin declares it external."""
    return libdevice.fmod(a, b)


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def np_max(x, y):
    """np.maximum as NumPy computes it (FK7): x if x > y or x is NaN, else y."""
    if x > y or x != x:
        return x
    return y


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def u64(x):
    """An integer as uint64 (RG3: no int64 operand ever meets a uint64)."""
    return M_U64(x)


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def rng_u1(h):
    """u1 of a uint64 hash (v1.15 G3), exact."""
    u1, u2 = _R._rng_uniforms_dev(h)
    return u1


def _f32_src(x):
    return float32(x)           # the one narrowing of B: bio_temperature = float32(T) (cvt.rn.f32.f64, MB3)


f32 = cuda.jit(device=True, fastmath=False, lto=False, cache=True)(_f32_src)       # float32 of the temperature store
sm64 = _R._splitmix64_dev
rng_hash5 = _R._rng_hash_dev


# ============================================================================================= kernel sources (plain Python)
def _derive_bio(before, after, reason):
    """derive_parcels_state with the DEAD rows of BS5: (ALIVE -> DEAD, NONE) and (DEAD -> DEAD, NONE) give state 0; every
    other pair is the skeleton's table."""
    if after == DEAD and reason == 0 and (before == ALIVE or before == DEAD):
        return 0
    return _derive_state(before, after, reason)


def _bio_sample_kernel(elem, lon, lat, z, elem_ji, nlev_e, t_axes, temp_a, temp_b, mode_end, alpha_end, beta_end, out):
    """The test kernel of the temperature twin: T (TS2-TS4) of each entry at its end element."""
    i = cuda.grid(1)
    if i >= out.shape[0]:
        return
    out[i] = _sample_t(elem[i], lon[i], lat[i], z[i], elem_ji, nlev_e, t_axes, temp_a, temp_b, mode_end, alpha_end,
                       beta_end)


def _bio_apply_kernel(slots, pid, step_i, lon, lat, z_in, status_in, reason_in, elem,
                      elem_ji, nlev_e, nx, zw, e3b_f, t_axes, temp_a, temp_b, mode_end, alpha_end, beta_end,
                      bio_stage, bio_cause, bio_age, bio_ssteps, bio_length, bio_out, bio_temp,
                      lethal_bounds, lethal_cold, lethal_warm, mig_bounds, day_depth, night_depth, kz_nsub, kz_nsub_b,
                      kz_a, kz_b, sunrise, sunset,
                      dt_days, d_steps, dz_max, c1, c2, tthres, hatch, feeding, beaching, lethal_mode, mig_mode,
                      day_flag, t_end, kz_mode, kz_const, abs_dt, seed, nlb, nmb, egg_b, egg_f0, z_out, status_out,
                      reason_out, n_nan_counter):
    """The test kernel of the ``bio_apply`` twin: B for each entry (slot, particle_id, end element given)."""
    i = cuda.grid(1)
    if i >= slots.shape[0]:
        return
    zo, so, ro, f = _bio_b(slots[i], pid[i], step_i, lon[i], lat[i], z_in[i], status_in[i], reason_in[i], elem[i],
                           elem_ji, nlev_e, nx, zw, e3b_f, t_axes, temp_a, temp_b, mode_end, alpha_end, beta_end,
                           bio_stage, bio_cause, bio_age, bio_ssteps, bio_length, bio_out, bio_temp,
                           lethal_bounds, lethal_cold, lethal_warm, mig_bounds, day_depth, night_depth, kz_nsub,
                           kz_nsub_b, kz_a, kz_b, sunrise, sunset,
                           dt_days, d_steps, dz_max, c1, c2, tthres, hatch, feeding, beaching, lethal_mode, mig_mode,
                           day_flag, t_end, kz_mode, kz_const, abs_dt, seed, nlb, nmb, egg_b, egg_f0)
    z_out[i] = zo
    status_out[i] = so
    reason_out[i] = ro
    if f != 0:
        cuda.atomic.add(n_nan_counter, 0, 1)


def _bio_exit_kernel(slots, status_before, status_after, bio_stage, bio_cause):
    """The test kernel of the ``bio_record_exit`` twin (BS6 (3))."""
    i = cuda.grid(1)
    if i >= slots.shape[0]:
        return
    p = slots[i]
    if status_before[i] == ALIVE and status_after[i] == OUTSIDE:
        st = bio_stage[p]
        if st >= 1 and st <= 3:
            bio_stage[p] = 0
            bio_cause[p] = 3


def _kelp_bio_kernel(launch_list, list_offset, n_launch, write_state, step_i,
                     particle_id, lon, lat, z, kelp_status, failure_reason, slot_state, state,
                     gh_offsets, gh_node_ids, cell_size, lon_min, lat_min, gnx, gny, wrap_lon, far_rows,
                     nodes_lon, nodes_lat, node_xyz, node_to_elems, node_to_elems_count, elem_nodes,
                     node_sc, elem_geom, elem_n,
                     elem_ji, nlev_e, nx, zw, e3b_f,
                     bio_stage, bio_cause, bio_age, bio_ssteps, bio_length, bio_out, bio_temp,
                     lethal_bounds, lethal_cold, lethal_warm, mig_bounds, day_depth, night_depth, kz_nsub, kz_nsub_b,
                     kz_a, kz_b, sunrise, sunset, t_axes, temp_a, temp_b, n_nan_counter, mode_end, alpha_end, beta_end,
                     day_flag, t_end,
                     dt_days, d_steps, dz_max, c1, c2, tthres, hatch, feeding, beaching, lethal_mode, mig_mode,
                     kz_mode, kz_const, abs_dt, seed, nlb, nmb, egg_b, egg_f0,
                     cap_on, cap_lon, cap_lat, cap_z, cap_sb, cap_sa, cap_ra, cap_elem,
                     cap_stage, cap_cause, cap_age, cap_ssteps, cap_length, cap_out, cap_temp):
    """The biology kernel of BS6 (option B), run right after the unchanged step kernel over the same launch list. Per
    listed slot that is not RETIRED: (2) iff ALIVE (as the step kernel left it): B; (3) iff OUTSIDE and 1 <= bio_stage <= 3:
    bio_stage = 0, bio_cause = 3 (the invariant form: the kinematic step is the only writer of OUTSIDE); (4) for the slots
    where (2) ran: ``state = derive_parcels_state(ALIVE, kelp_status, failure_reason)``. The capture (VG7) is written at
    the start, before B and the death record, for the slots where (2) or (3) applies; status_before is ALIVE for each.
    A slot already DEAD at the start (D-296 M1) gets only ``state`` of BS5's pair (DEAD -> DEAD, NONE) = 0, iff PENDING
    or ACTIVE (the step kernel's table has no such pair): no B, no death record, no capture entry, nothing else."""
    t = cuda.grid(1)
    if t >= n_launch:
        return
    p = launch_list[list_offset + t]
    if slot_state[p] == RETIRED:
        return
    status = kelp_status[p]
    if status == DEAD:                              # BS6 (4) "Already-dead larvae": `state` only
        if write_state != 0 and (slot_state[p] == PENDING or slot_state[p] == ACTIVE):
            state[p] = _derive_bio(DEAD, DEAD, 0)
        return
    alive = status == ALIVE
    st0 = bio_stage[p]
    exiting = status == OUTSIDE and st0 >= 1 and st0 <= 3
    if not (alive or exiting):
        return
    e_end = -1
    if alive:                                       # TS6: the end element, found at the post-kinematic position
        nn_e, e_f, ok_f = _find(lon[p], lat[p], gh_offsets, gh_node_ids, cell_size, lon_min, lat_min, gnx, gny,
                                wrap_lon, far_rows, nodes_lon, nodes_lat, node_xyz, node_to_elems,
                                node_to_elems_count, elem_nodes, node_sc, elem_geom, elem_n)
        if ok_f:
            e_end = e_f
    if cap_on != 0:                                 # G6.7's capture: B's input, before B and the death record
        cap_lon[p] = lon[p]
        cap_lat[p] = lat[p]
        cap_z[p] = z[p]
        cap_sb[p] = ALIVE
        cap_sa[p] = status
        cap_ra[p] = failure_reason[p]
        cap_elem[p] = e_end
        cap_stage[p] = st0
        cap_cause[p] = bio_cause[p]
        cap_age[p] = bio_age[p]
        cap_ssteps[p] = bio_ssteps[p]
        cap_length[p] = bio_length[p]
        cap_out[p] = bio_out[p]
        cap_temp[p] = bio_temp[p]
    if alive:
        z_new, status_new, reason_new, failed = _bio_b(
            p, particle_id[p], step_i, lon[p], lat[p], z[p], status, failure_reason[p], e_end,
            elem_ji, nlev_e, nx, zw, e3b_f, t_axes, temp_a, temp_b, mode_end, alpha_end, beta_end,
            bio_stage, bio_cause, bio_age, bio_ssteps, bio_length, bio_out, bio_temp,
            lethal_bounds, lethal_cold, lethal_warm, mig_bounds, day_depth, night_depth, kz_nsub, kz_nsub_b, kz_a, kz_b,
            sunrise, sunset,
            dt_days, d_steps, dz_max, c1, c2, tthres, hatch, feeding, beaching, lethal_mode, mig_mode,
            day_flag, t_end, kz_mode, kz_const, abs_dt, seed, nlb, nmb, egg_b, egg_f0)
        z[p] = z_new
        kelp_status[p] = status_new
        failure_reason[p] = reason_new
        if failed != 0:
            cuda.atomic.add(n_nan_counter, 0, 1)
    if kelp_status[p] == OUTSIDE:                   # BS6 (3), invariant form
        st = bio_stage[p]
        if st >= 1 and st <= 3:
            bio_stage[p] = 0
            bio_cause[p] = 3
    if alive and write_state != 0 and (slot_state[p] == PENDING or slot_state[p] == ACTIVE):
        state[p] = _derive_bio(ALIVE, kelp_status[p], failure_reason[p])


_B_SOURCES = (("_fold", _bcore._fold), ("bio_exp", _bcore.bio_exp), ("_t_level", _bcore._t_level),
              ("_trilinear", _bcore._trilinear), ("_sample_t", _bcore._sample_t), ("_is_day", _bcore._is_day),
              ("_kz_level", _bcore._kz_level), ("_kz_layer", _bcore._kz_layer), ("_walk_kz", _bcore._walk_kz),
              ("_bio_b", _bcore._bio_b))
_DEVICE_SOURCES = _B_SOURCES + (("_derive_bio", _derive_bio),)
_KERNEL_SOURCES = (("_bio_sample_kernel", _bio_sample_kernel), ("_bio_apply_kernel", _bio_apply_kernel),
                   ("_bio_exit_kernel", _bio_exit_kernel), ("_kelp_bio_kernel", _kelp_bio_kernel))
_KERNEL_NAMES = tuple(n for n, _ in _KERNEL_SOURCES)
# the plain sources are reachable only through ``_KERNEL_SOURCES``: the module attributes of the kernel names are the
# dispatchers (module ``__getattr__``), as ``device_kernels()`` / ``kernel_overload_count`` / the PTX and IR scans read them
del _bio_sample_kernel, _bio_apply_kernel, _bio_exit_kernel, _kelp_bio_kernel

# ============================================================================================= the builder
_BUILT: dict = {}


def _cache_tag(nemo):
    """Short hash of every source the compiled biology code depends on (numba's cache index does not see globals)."""
    h = hashlib.sha1(_K._cache_tag(nemo).encode())
    for mod in (_bcore, sys.modules[__name__], _R):
        h.update(Path(mod.__file__).read_bytes())
    return h.hexdigest()[:10]


def _rebuilt(src, g, name, tag):
    fn = types.FunctionType(src.__code__, g, name, src.__defaults__, src.__closure__)
    fn.__qualname__ = f"{name}__{tag}"
    fn.__module__ = __name__
    return fn


def _build():
    """The biology device functions and kernels over the bound grid device module (cached per module)."""
    nemo = _K.device_module()
    b = _BUILT.get(nemo.__name__)
    if b is not None and b["nemo"] is nemo:
        return b
    _K.step_kernel(nemo)
    g = dict(_K._BUILT[nemo.__name__][1])           # the skeleton's and the grid module's names (_step_slot, _find, ...)
    me = sys.modules[__name__]
    g.update((k, getattr(me, k)) for k in ("fabs", "fmod", "np_max", "u64", "rng_u1", "f32", "sm64", "rng_hash5"))
    g.update(_CONSTANTS)
    g["__name__"] = __name__
    tag = _cache_tag(nemo)
    out = {"nemo": nemo, "tag": tag}
    for name, src in _DEVICE_SOURCES:
        g[name] = cuda.jit(device=True, fastmath=False, lto=False, cache=True)(_rebuilt(src, g, name, tag))
    for name, src in _KERNEL_SOURCES:
        g[name] = cuda.jit(fastmath=False, lto=False, cache=True)(_rebuilt(src, g, name, tag))
        out[name] = g[name]
    out["globals"] = g
    _BUILT[nemo.__name__] = out
    return out


def __getattr__(name):
    """The kernel dispatchers are built on first access (``device_kernels()``, ``_module_kernels``)."""
    if name in _KERNEL_NAMES:
        return _build()[name]
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def bio_kernel(nemo=None):
    """The biology kernel of BS6 (a dispatcher; compiles at its first launch)."""
    return _build()["_kelp_bio_kernel"]


# ============================================================================================= signatures and scan twin
def _arr(dt, nd=1):
    from numba import types as nt
    return nt.Array(dt, nd, "C")


def _bio_block_types():
    from numba import types as nt
    i1, u2, i4, i8, f4, f8, u8 = nt.int8, nt.uint16, nt.int32, nt.int64, nt.float32, nt.float64, nt.uint64
    cols = (_arr(i1), _arr(i1), _arr(i4), _arr(i4), _arr(f8), _arr(u2), _arr(f4))
    # lethal (3), migration bounds, depths (2), kz_nsub, kz_nsub_b, kz_a, kz_b (flat views), sunrise, sunset, t_axes
    tabs = (_arr(f8), _arr(f8), _arr(f8), _arr(i8), _arr(f8), _arr(f8), _arr(i4, 2), _arr(i4, 2), _arr(f4), _arr(f4),
            _arr(f8), _arr(f8), _arr(f8))
    rec = (_arr(f4, 3), _arr(f4, 3), _arr(i8))
    scal = (i8, f8, f8, i8, f8) + (f8, i8, f8, f8, f8, f8, f8, f8, i8, i8, i8, i8, f8, f8, u8, i8, i8, f8, f8)
    cap = (i8, _arr(f8), _arr(f8), _arr(f8), _arr(i1), _arr(i1), _arr(i1), _arr(i4)) + cols[:-1] + (_arr(f4),)
    return cols + tabs + rec + scal + cap


def kernel_signatures():
    """{kernel name: (argument types, ...)} of the biology kernels as they are launched (FK11 (1))."""
    from numba import types as nt
    nemo = _K.device_module()
    i1, i4, i8, f4, f8 = nt.int8, nt.int32, nt.int64, nt.float32, nt.float64
    search, cgrid = nemo.static_types()
    # launch_list, list_offset, n_launch, write_state, step_i; particle_id, lon, lat, z, kelp_status, failure_reason,
    # slot_state, state; the search statics and PW5 tables; elem_ji, nlev_e, nx, zw, e3b_f; the biology block
    head = (_arr(i4), i8, i8, i8, i8, _arr(i8), _arr(f8), _arr(f8), _arr(f8), _arr(i1), _arr(i1), _arr(nt.uint8), _arr(i4))
    grid = (cgrid[1], cgrid[2], cgrid[3], cgrid[7], cgrid[8])
    step = (head + search + nemo.table_types() + grid + _bio_block_types(),)
    stat = (_arr(i8, 2), _arr(i4), i8, _arr(f8))
    rec3 = (_arr(f4, 3), _arr(f4, 3), i8, f8, f8)
    # elem, lon, lat, z; elem_ji, nlev_e, t_axes; the records and the time blend; out
    sample = ((_arr(i8), _arr(f8), _arr(f8), _arr(f8), stat[0], stat[1], _arr(f8)) + rec3 + (_arr(f8),),)
    cols = (_arr(i1), _arr(i1), _arr(i4), _arr(i4), _arr(f8), _arr(nt.uint16), _arr(f4))
    tabs = (_arr(f8), _arr(f8), _arr(f8), _arr(i8), _arr(f8), _arr(f8), _arr(i4, 2), _arr(i4, 2), _arr(f4), _arr(f4),
            _arr(f8), _arr(f8))
    apply = ((_arr(i8), _arr(i8), i8, _arr(f8), _arr(f8), _arr(f8), _arr(i1), _arr(i1), _arr(i8), _arr(i8, 2), _arr(i4),
              i8, _arr(f8), _arr(f8), _arr(f8), _arr(f4, 3), _arr(f4, 3), i8, f8, f8) + cols + tabs
             + (f8, i8, f8, f8, f8, f8, f8, f8, i8, i8, i8, i8, f8, i8, f8, f8, nt.uint64, i8, i8, f8, f8)
             + (_arr(f8), _arr(i1), _arr(i1), _arr(i8)),)
    exit_ = ((_arr(i8), _arr(i1), _arr(i1), _arr(i1), _arr(i1)),)
    return {"_bio_sample_kernel": sample, "_bio_apply_kernel": apply, "_bio_exit_kernel": exit_,
            "_kelp_bio_kernel": step}


def bio_unit():
    """The twin builder's unit of this module (``_twin.twin_ptx``): (globals, [(name, plain source, is_device)])."""
    me = sys.modules[__name__]
    base = dict(vars(me))
    base.update(_CONSTANTS)
    funcs = [(n, s, True) for n, s in _DEVICE_SOURCES] + [(n, s, False) for n, s in _KERNEL_SOURCES]
    return base, funcs


def scan_twin_ptx(kernel_name, argtypes):
    """FK11 (1): the PTX of a biology kernel compiled from the same source and the options of its production dispatcher
    (AC1, MM1). Biology calls no ``_mathfn`` wrapper (MB4); the grid module's device functions, the skeleton's and this
    module's are rebuilt over one twin globals dict (``_twin.twin_ptx``)."""
    if kernel_name not in _KERNEL_NAMES:
        raise ValueError(f"scan_twin_ptx: {kernel_name!r} is not a kernel of {__name__}")
    nemo = _K.device_module()
    prod = _build()[kernel_name]
    h_base, h_funcs = _twin.dispatcher_unit(sys.modules[__name__])
    # FK11 (1): libdevice's fmod body (a plain ``mul.f64`` by 2**54, a NaN ``mov.f32``) must not enter the scanned text; as
    # the FK8 wrappers are in the grid module's twin, ``fmod`` is an external declaration here (no body). Production
    # still calls ``__nv_fmod`` (FK11 (2) lists it).
    ext_fmod = cuda.declare_device("parcels_twin_ext_fmod", "float64(float64, float64)")
    h_base["fmod"] = ext_fmod
    helpers = (h_base, [f for f in h_funcs if f[0] != "fmod"])
    b_base, b_funcs = bio_unit()
    b_base["fmod"] = ext_fmod
    from numba.cuda.cudadrv import nvvm as _nvvm_mod

    cu_cls = _nvvm_mod.CompilationUnit
    orig = cu_cls.compile

    def compile_with_log(self):                      # the NVVM log is lost when compile_program raises
        try:
            return orig(self)
        except Exception as e:
            raise RuntimeError(f"NVVM failed for {kernel_name}: {self.get_log()}") from e

    cu_cls.compile = compile_with_log
    try:
        return _twin.twin_ptx(kernel_name, argtypes, prod,
                              [_twin.dispatcher_unit(nemo), _K.skeleton_unit(), helpers, (b_base, b_funcs)])
    finally:
        cu_cls.compile = orig


# ============================================================================================= device columns (BS3)
def _upload(a, tag=LEDGER_TAG_BIOLOGY):
    """One ledger allocation and a bit-for-bit H2D copy of the host array ``a`` (an empty array gets one zero element)."""
    a = np.ascontiguousarray(a)
    if a.size == 0:
        a = np.zeros((1,) * max(a.ndim, 1), dtype=a.dtype)
    d = _ledger.device_alloc(a.shape, a.dtype, tag)
    d.copy_to_device(a)
    return d


def _check_temperature_dtype(temperature_dtype, who):
    if temperature_dtype is not None and np.dtype(temperature_dtype) != np.dtype(np.float32):
        raise ValueError(f"{who}: temperature_dtype must be np.float32 or None (BO8, D-273 M2), got {temperature_dtype!r}")


@dataclass
class DeviceBiology:
    """The device biology columns (MERGE_SPEC v1.83 BS3, BS10); fields as the contract stub."""

    bio_stage: object
    bio_cause: object
    bio_age_steps: object
    bio_stage_steps: object
    bio_length: object
    bio_out_steps: object
    bio_temperature: object | None = None

    @property
    def capacity(self) -> int:
        return int(self.bio_stage.shape[0])


def allocate_device_biology(capacity: int, temperature_dtype: object | None) -> DeviceBiology:
    """A DeviceBiology of ``capacity`` FREE slots (MERGE_SPEC v1.83 BS3, BS10), ledger tag "biology"."""
    return _allocate_biology(capacity, temperature_dtype, LEDGER_TAG_BIOLOGY, "allocate_device_biology")


def _allocate_biology(capacity, temperature_dtype, tag: str, who: str) -> DeviceBiology:
    """``allocate_device_biology`` with a ledger tag ("probe" only for the test capture, D-291 P4)."""
    if isinstance(capacity, bool) or not isinstance(capacity, (int, np.integer)) or int(capacity) < 1:
        raise ValueError(f"{who}: capacity must be an integer >= 1, got {capacity!r}")
    _check_temperature_dtype(temperature_dtype, who)
    n = int(capacity)
    cols = {c: _upload(np.zeros(n, _DTYPES[c]), tag) for c in _COLUMNS[:-1]}
    temp = None if temperature_dtype is None else _upload(np.full(n, _NAN32, np.float32), tag)
    return DeviceBiology(cols["bio_stage"], cols["bio_cause"], cols["bio_age_steps"], cols["bio_stage_steps"],
                         cols["bio_length"], cols["bio_out_steps"], temp)


def _transfer_args(dbio, bsoa, slots, columns, who):
    cap = int(dbio.capacity)
    if int(bsoa.capacity) != cap:
        raise ValueError(f"{who}: the host columns hold {bsoa.capacity} slots, the device columns {cap}")
    if columns is None:
        cols = _COLUMNS if (bsoa.bio_temperature is not None or dbio.bio_temperature is not None) else _COLUMNS[:-1]
    else:
        cols = tuple(columns)
        unknown = [c for c in cols if c not in _COLUMNS]
        if unknown:
            raise ValueError(f"{who}: unknown column(s) {unknown}; the columns are {list(_COLUMNS)}")
    for c in cols:
        h, d = getattr(bsoa, c), getattr(dbio, c)
        if h is None or d is None:
            raise ValueError(f"{who}: column {c} is missing on the {'host' if h is None else 'device'} side")
        if h.dtype != np.dtype(_DTYPES[c]) or d.dtype != np.dtype(_DTYPES[c]) or h.shape != d.shape:
            raise ValueError(f"{who}: column {c} has dtype/shape host {h.dtype}{h.shape}, device {d.dtype}{d.shape}, "
                             f"expected {np.dtype(_DTYPES[c]).name}({cap},)")
    if slots is not None:
        slots = np.asarray(slots)
        if slots.ndim != 1 or slots.dtype.kind not in "iu":
            raise ValueError(f"{who}: slots must be a 1-D integer array")
        slots = slots.astype(np.int64)
        if slots.size and ((slots < 0) | (slots >= cap)).any():
            raise ValueError(f"{who}: slots outside [0, {cap})")
    return cols, slots


def biology_to_device(dbio: DeviceBiology, bsoa, slots: I64 | None = None, columns: Sequence[str] | None = None) -> None:
    """Copy host biology columns to the device bit for bit (as ``soa_to_device``, MERGE_SPEC v1.49 DS6)."""
    cols, slots = _transfer_args(dbio, bsoa, slots, columns, "biology_to_device")
    for c in cols:
        h, d = getattr(bsoa, c), getattr(dbio, c)
        if slots is None:
            d.copy_to_device(np.ascontiguousarray(h))
        elif slots.size:
            full = d.copy_to_host()                      # integer-only scatter: the slots' bytes replace the device's
            full[slots] = h[slots]
            d.copy_to_device(full)


def biology_to_host(dbio: DeviceBiology, bsoa, slots: I64 | None = None, columns: Sequence[str] | None = None) -> None:
    """Copy device biology columns into the host BiologySoA bit for bit (HD2 (vi))."""
    cols, slots = _transfer_args(dbio, bsoa, slots, columns, "biology_to_host")
    for c in cols:
        h, d = getattr(bsoa, c), getattr(dbio, c)
        full = d.copy_to_host()
        if slots is None:
            h[...] = full
        elif slots.size:
            h[slots] = full[slots]


# ============================================================================================= tables (LT4, DV2, SN2, RW4)
@dataclass
class DeviceBioTables:
    """The device copies of the setting tables and the sun table; fields as the contract stub."""

    lethal_bounds: object
    lethal_cold: object
    lethal_warm: object
    migration_bounds_steps: object
    day_depth_m: object
    night_depth_m: object
    kz_nsub_const: object | None
    sunrise: object
    sunset: object
    sun_date: object | None = None
    t_axes: object | None = None


def upload_bio_tables(constants, kz_nsub_const: I32 | None, ny: int, nx: int, t_axes: F64) -> DeviceBioTables:
    """Allocate and fill DeviceBioTables once at setup (MERGE_SPEC v1.87 LT4, v1.88 DV2, v1.89 RW4, v1.83 BS10)."""
    for name, v in (("ny", ny), ("nx", nx)):
        if isinstance(v, bool) or not isinstance(v, (int, np.integer)) or int(v) < 1:
            raise ValueError(f"upload_bio_tables: {name} must be an integer >= 1, got {v!r}")
    ny, nx = int(ny), int(nx)
    axes = np.asarray(t_axes)
    if axes.dtype != np.float64 or axes.ndim != 1 or axes.shape[0] < nx + ny + 2:
        raise ValueError(f"upload_bio_tables: t_axes must be float64 (nx + ny + K,) with nx = {nx}, ny = {ny}, K >= 2, "
                         f"got {axes.dtype} {axes.shape} (MERGE_SPEC v1.85 TS2)")
    if constants.kz_mode == 1:
        if kz_nsub_const is not None:
            raise ValueError("upload_bio_tables: kz_nsub_const is given in Kz file mode (RW4: the counts come with the "
                             "Kz records)")
        nsub = None
    else:
        if kz_nsub_const is None:
            raise ValueError("upload_bio_tables: kz_nsub_const is missing in Kz constant mode (RW4)")
        a = np.asarray(kz_nsub_const)
        if a.dtype != np.int32 or a.shape != (ny, nx):
            raise ValueError(f"upload_bio_tables: kz_nsub_const must be int32 ({ny}, {nx}), got {a.dtype} {a.shape}")
        nsub = _upload(a)
    sun = np.zeros((3, ny, nx), np.float64)
    return DeviceBioTables(
        _upload(np.asarray(constants.lethal_bounds, np.float64)), _upload(np.asarray(constants.lethal_cold, np.float64)),
        _upload(np.asarray(constants.lethal_warm, np.float64)),
        _upload(np.asarray(constants.migration_bounds_steps, np.int64)),
        _upload(np.asarray(constants.day_depth_m, np.float64)), _upload(np.asarray(constants.night_depth_m, np.float64)),
        nsub, _upload(sun), _upload(sun), None, _upload(axes))


def upload_sun_table(tables: DeviceBioTables, sun, stream=None) -> None:
    """Upload one SunTable into ``tables`` bit for bit (MERGE_SPEC v1.88 SN2), ordered on ``stream`` (None: the
    synchronous copy), and set tables.sun_date. The host arrays may be reused on return."""
    pairs = (("sunrise", tables.sunrise, sun.sunrise), ("sunset", tables.sunset, sun.sunset))
    for name, d, h in pairs:                       # both are checked before either is copied
        if not isinstance(h, np.ndarray) or h.dtype != np.float64 or h.shape != tuple(d.shape):
            raise ValueError(f"upload_sun_table: SunTable.{name} must be float64 {tuple(d.shape)}, got "
                             f"{getattr(h, 'dtype', type(h).__name__)} {getattr(h, 'shape', '')} (MERGE_SPEC v1.88 SN2)")
    for _, d, h in pairs:
        d.copy_to_device(np.ascontiguousarray(h), stream=0 if stream is None else stream)
    tables.sun_date = sun.date_utc


# ============================================================================================= Kz ring (KZ7)
@dataclass
class DeviceKzSlot:
    """One slot of the Kz ring in file mode (MERGE_SPEC v1.89 KZ7); fields as the stub."""

    record: int
    kz: object
    kz_nsub: object
    ready: object
    released: object


def allocate_kz_slots(depth: int, K: int, ny: int, nx: int) -> tuple[DeviceKzSlot, ...]:
    """``depth`` empty DeviceKzSlots (record -1), 4*K*ny*nx + 4*ny*nx B each, ledger tag "ring" (MERGE_SPEC v1.89 KZ7)."""
    for name, v in (("depth", depth), ("K", K), ("ny", ny), ("nx", nx)):
        if isinstance(v, bool) or not isinstance(v, (int, np.integer)) or int(v) < 1:
            raise ValueError(f"allocate_kz_slots: {name} must be an integer >= 1, got {v!r}")
    depth, K, ny, nx = int(depth), int(K), int(ny), int(nx)
    _context.ensure_live_context()
    slots = []
    for _ in range(depth):
        kz = _ledger.device_alloc((K, ny, nx), np.float32, LEDGER_TAG_KZ)
        nsub = _ledger.device_alloc((ny, nx), np.int32, LEDGER_TAG_KZ)
        slots.append(DeviceKzSlot(-1, kz, nsub, cuda.event(timing=False), cuda.event(timing=False)))
    return tuple(slots)


def load_kz_record(slot: DeviceKzSlot, kz_record, stream) -> object:
    """Load one cleaned Kz record into a slot on ``stream`` (MERGE_SPEC v1.89 KZ7, as ``load_record``, RT5): wait on
    slot.released, copy kz and kz_nsub (no arithmetic), record slot.ready. Returns the event after which the host
    buffers may be reused."""
    pairs = (("kz", slot.kz, kz_record.kz), ("kz_nsub", slot.kz_nsub, kz_record.kz_nsub))
    for name, d, h in pairs:                       # both are checked before either is copied
        if not isinstance(h, np.ndarray) or h.dtype != d.dtype or h.shape != tuple(d.shape):
            raise ValueError(f"load_kz_record: {name} must be a {d.dtype.name} host array of shape {tuple(d.shape)}, "
                             f"got {getattr(h, 'dtype', type(h).__name__)} {getattr(h, 'shape', '')} "
                             f"(MERGE_SPEC v1.89 KZ7)")
    _context.ensure_live_context()
    slot.released.wait(stream)
    slot.record = int(kz_record.record)
    for _, d, h in pairs:
        d.copy_to_device(np.ascontiguousarray(h), stream=stream)
    copied = cuda.event(timing=False)
    copied.record(stream)                          # the host buffers may be reused after this event
    slot.ready.record(stream)
    return copied


# ============================================================================================= the launch block (BS6)
@dataclass
class BioCapture:
    """Test capture of one step's pre-biology state (MERGE_SPEC v1.93 VG7); fields as the contract stub."""

    lon: object
    lat: object
    z: object
    status_before: object
    status_after: object
    reason_after: object
    elem_end: object
    biology: DeviceBiology


def allocate_bio_capture(capacity: int, temperature_dtype: object | None) -> BioCapture:
    """A BioCapture of ``capacity`` slots (test only; ledger tag "probe": outside the plan, D-291 P4)."""
    if isinstance(capacity, bool) or not isinstance(capacity, (int, np.integer)) or int(capacity) < 1:
        raise ValueError(f"allocate_bio_capture: capacity must be an integer >= 1, got {capacity!r}")
    _check_temperature_dtype(temperature_dtype, "allocate_bio_capture")
    n, tg = int(capacity), LEDGER_TAG_PROBE
    return BioCapture(_upload(np.zeros(n, np.float64), tg), _upload(np.zeros(n, np.float64), tg),
                      _upload(np.zeros(n, np.float64), tg),
                      _upload(np.zeros(n, np.int8), tg), _upload(np.zeros(n, np.int8), tg), _upload(np.zeros(n, np.int8), tg),
                      _upload(np.full(n, -1, np.int32), tg),
                      _allocate_biology(n, temperature_dtype, tg, "allocate_bio_capture"))


@dataclass
class BiologyLaunch:
    """The biology argument block of the biology kernel (MERGE_SPEC v1.83 BS6); fields as the contract stub.

    Beyond the fields: ``nan_counter()`` / ``take_nan_count()``, an int64 device counter of the larva-steps in TS4's
    failure state (BiologyCounts.n_nan_t_steps). It is a single 8 B array allocated through ``device_alloc`` with the
    ledger tag "biology" (the plan's static entry ``bio_nan_counter`` 8, D-291 P4; a field would break the binding)."""

    biology: DeviceBiology
    tables: DeviceBioTables
    constants: object
    scalars: object
    kz_a: DeviceKzSlot | None = None
    kz_b: DeviceKzSlot | None = None
    capture: BioCapture | None = None

    def __post_init__(self):
        self._nan_counter = None

    def nan_counter(self):
        """The device int64 counter (1,) the kernel adds to; allocated on first use."""
        if self._nan_counter is None:
            self._nan_counter = _ledger.device_alloc((1,), np.int64, LEDGER_TAG_BIOLOGY)
            self._nan_counter.copy_to_device(np.zeros(1, np.int64))
        return self._nan_counter

    def take_nan_count(self) -> int:
        """The failure-state larva-steps counted since the last call (synchronises the device), and reset it."""
        c = self.nan_counter()
        n = int(c.copy_to_host()[0])
        if n:
            c.copy_to_device(np.zeros(1, np.int64))
        return n


def bio_kernel_args(launch: BiologyLaunch, dev, tables, slot_a, slot_b, dsoa, write_state: int = 1) -> tuple:
    """The argument tuple of ``_kelp_bio_kernel`` (order of ``kernel_signatures()``), for ``_parity.launch_step``.

    ``dev`` / ``tables`` are the mesh's DeviceStatics and PW5Tables (as for ``_parity.step_args``), ``slot_a`` /
    ``slot_b`` the bracket's DeviceRecordSlots (their ``temp`` arrays are read), ``dsoa`` the DeviceSoA (its columns and
    launch list are read and written; its columns stand in for the capture arrays when no capture is attached).
    ``launch.scalars.step_i`` is the kernel's ``step_i``."""
    c, s, bio, tab = launch.constants, launch.scalars, launch.biology, launch.tables
    if c.daynight_mode == 0 and c.dz_max_m > 0.0 and tab.sun_date is None:
        raise ValueError("bio_kernel_args: the astronomical day / night with v_max > 0 needs an uploaded SunTable "
                         "(upload_sun_table, MERGE_SPEC v1.88 SN2, SN3)")
    if bio.bio_temperature is None:
        raise ValueError("bio_kernel_args: the biology run needs the bio_temperature column (BO8)")
    if slot_a.temp is None or slot_b.temp is None:
        raise ValueError("bio_kernel_args: the bracket slots hold no `temp` (the plan's tracers must list 'temp', BH6)")
    if int(s.idx_a) != int(slot_a.record) or int(s.idx_b) != int(slot_b.record):
        raise ValueError(f"bio_kernel_args: the slots hold records ({slot_a.record}, {slot_b.record}), the step's "
                         f"bracket is ({s.idx_a}, {s.idx_b})")
    if c.kz_mode == 1:                       # file mode: the Kz ring slots of the step's bracket (KZ7)
        ka, kb = launch.kz_a, launch.kz_b
        if ka is None or kb is None:
            raise ValueError("bio_kernel_args: the Kz file mode needs the DeviceKzSlots kz_a and kz_b (KZ7)")
        if int(s.idx_a) != int(ka.record) or int(s.idx_b) != int(kb.record):
            raise ValueError(f"bio_kernel_args: the Kz slots hold records ({ka.record}, {kb.record}), the step's "
                             f"bracket is ({s.idx_a}, {s.idx_b})")
        for k in (ka, kb):
            if tuple(k.kz.shape) != tuple(slot_a.temp.shape) or tuple(k.kz_nsub.shape) != tuple(slot_a.temp.shape[1:]):
                raise ValueError(f"bio_kernel_args: a Kz slot has shapes {tuple(k.kz.shape)}, {tuple(k.kz_nsub.shape)}, "
                                 f"the record ring's are {tuple(slot_a.temp.shape)} (KZ7)")
        kz_args = (ka.kz_nsub, kb.kz_nsub, ka.kz.ravel(), kb.kz.ravel())        # ravel(): views, no copy
    else:
        if launch.kz_a is not None or launch.kz_b is not None:
            raise ValueError("bio_kernel_args: constant Kz mode takes no Kz slot (kz_a, kz_b must be None)")
        if tab.kz_nsub_const is None:
            raise ValueError("bio_kernel_args: constant Kz mode needs tables.kz_nsub_const (RW4)")
        # constant mode never reads kz_a / kz_b: flat views of the temperature slots stand in (no allocation)
        kz_args = (tab.kz_nsub_const, tab.kz_nsub_const, slot_a.temp.ravel(), slot_b.temp.ravel())
    cap = launch.capture
    if cap is None:
        capt = (0, dsoa.lon, dsoa.lat, dsoa.z, dsoa.kelp_status, dsoa.kelp_status, dsoa.kelp_status, dsoa.elem,
                bio.bio_stage, bio.bio_cause, bio.bio_age_steps, bio.bio_stage_steps, bio.bio_length,
                bio.bio_out_steps, bio.bio_temperature)
    else:
        cb = cap.biology
        capt = (1, cap.lon, cap.lat, cap.z, cap.status_before, cap.status_after, cap.reason_after, cap.elem_end,
                cb.bio_stage, cb.bio_cause, cb.bio_age_steps, cb.bio_stage_steps, cb.bio_length, cb.bio_out_steps,
                cb.bio_temperature)
    ca = dev.cgrid_args()                    # corners, elem_ji, nlev_e, nx, e2u_f, e1v_f, area_f, zw, e3b_f, ...
    return ((dsoa.launch_list, 0, 0, int(write_state), int(s.step_i), dsoa.particle_id, dsoa.lon, dsoa.lat, dsoa.z,
             dsoa.kelp_status, dsoa.failure_reason, dsoa.slot_state, dsoa.state)
            + dev.search_args() + tables.args() + (ca[1], ca[2], ca[3], ca[7], ca[8])
            + (bio.bio_stage, bio.bio_cause, bio.bio_age_steps, bio.bio_stage_steps, bio.bio_length, bio.bio_out_steps,
             bio.bio_temperature, tab.lethal_bounds, tab.lethal_cold, tab.lethal_warm, tab.migration_bounds_steps,
             tab.day_depth_m, tab.night_depth_m, *kz_args, tab.sunrise.ravel(), tab.sunset.ravel(),
             tab.t_axes, slot_a.temp, slot_b.temp, launch.nan_counter(),  # ravel(): views of the (3, ny, nx) arrays
             int(s.mode_end), float(s.alpha_end), float(s.beta_end), int(s.day_flag), float(s.t_end),
             float(c.dt_days), int(c.d_steps), float(c.dz_max_m), float(c.growth_c1), float(c.growth_c2),
             float(c.growth_t_thres), float(c.length_hatch_mm), float(c.length_feeding_mm), int(bool(c.beaching)),
             int(c.lethal_class_mode), int(c.migration_mode), int(c.kz_mode), float(c.kz_constant), float(c.abs_dt_s),
             np.uint64(c.seed), int(np.asarray(c.lethal_bounds).shape[0]),
             int(np.asarray(c.migration_bounds_steps).shape[0]), float(c.egg_b), float(c.egg_f0))
            + capt)


# ============================================================================================= GPU twins (parity API)
_MESHES: dict = {}


def _device_mesh(mesh):
    """(DeviceStatics, PW5Tables) of ``mesh``: its own if it is a GPU StepMesh, else built once from the CPU StepMesh's
    statics (the twin tests pass the CPU mesh) and kept."""
    dev = getattr(mesh.search, "device", None)
    if isinstance(dev, _P.DeviceStatics):
        return dev, _P.device_tables(mesh)
    hit = _MESHES.get(id(mesh.search))
    if hit is not None and hit[0] is mesh.search:
        return hit[1], hit[2]
    dev = _P.DeviceStatics(mesh.search)
    tables = _P.PW5Tables(dev)
    _MESHES[id(mesh.search)] = (mesh.search, dev, tables)
    return dev, tables


def _find_elements(mesh, lon, lat):
    dev, tables = _device_mesh(mesh)
    ns = types.SimpleNamespace(search=types.SimpleNamespace(device=dev), pw5=tables)
    return _P.find_elements(ns, lon, lat)


def _end_elements(mesh, lon, lat, elem_end, n):
    if elem_end is None:
        return _find_elements(mesh, lon, lat)
    return _B._end_elements(mesh, lon, lat, elem_end, n)


def _grid(n):
    bs = _K.BLOCK_SIZE
    return (n + bs - 1) // bs, bs


def _pu(a):
    a = np.ascontiguousarray(a)
    if a.size == 0:                      # a table with no entries (e.g. no class bounds): one unread zero element
        a = np.zeros((1,) * max(a.ndim, 1), dtype=a.dtype)
    return _P.upload(a, "parity")


def sample_temperature(mesh, tracer_a, tracer_b, scalars, lon: F64, lat: F64, z: F64, elem_end: I64 | None = None) -> F64:
    """GPU twin of ``sample_temperature`` (MERGE_SPEC v1.85 TS2-TS4, TS6)."""
    _B._check_tracers(tracer_a, tracer_b, scalars)
    n = int(np.shape(lon)[0])
    _B._check_arrays(n, lon=(np.asarray(lon), np.float64), lat=(np.asarray(lat), np.float64), z=(np.asarray(z), np.float64))
    lon, lat, z = (np.ascontiguousarray(a, dtype=np.float64) for a in (lon, lat, z))
    e = _end_elements(mesh, lon, lat, elem_end, n)
    out = np.empty(n, dtype=np.float64)
    if n == 0:
        return out
    axes = _B.t_axes_of(mesh.converted)
    dev, _ = _device_mesh(mesh)
    a = dev.arrays
    d_out = _ledger.device_alloc((n,), np.float64, "parity")
    kernel = _context.live_kernel(_build()["_bio_sample_kernel"])
    kernel[_grid(n)](_pu(e.astype(np.int64)), _pu(lon), _pu(lat), _pu(z), a["elem_ji"], a["nlev_e"], _pu(axes),
                     _pu(np.ascontiguousarray(tracer_a.temp)), _pu(np.ascontiguousarray(tracer_b.temp)),
                     int(scalars.mode_end), float(scalars.alpha_end), float(scalars.beta_end), d_out)
    return d_out.copy_to_host()


def bio_apply(mesh, bsoa, slots: I64, particle_id: I64, lon: F64, lat: F64, z: F64, kelp_status: I8,
              failure_reason: I8, tracer_a, tracer_b, kz_a, kz_b, kz_nsub_const: I32 | None, sun,
              constants, scalars, elem_end: I64 | None = None) -> tuple[F64, I8, I8]:
    """GPU twin of ``bio_apply`` (MERGE_SPEC v1.83 BS8; MB5): B in a test kernel, the host ``bsoa`` written after the
    download."""
    _B._check_tracers(tracer_a, tracer_b, scalars)
    _B._check_inputs(constants, kz_a, kz_b, sun, tracer_a.temp.shape)
    slots = np.asarray(slots)
    n = int(slots.shape[0])
    _B._check_arrays(n, slots=(slots, np.int64), particle_id=(np.asarray(particle_id), np.int64),
                     lon=(np.asarray(lon), np.float64), lat=(np.asarray(lat), np.float64), z=(np.asarray(z), np.float64),
                     kelp_status=(np.asarray(kelp_status), np.int8),
                     failure_reason=(np.asarray(failure_reason), np.int8))
    cap = bsoa.capacity
    if n and ((slots < 0) | (slots >= cap)).any():
        raise ValueError(f"bio_apply: slots outside [0, {cap})")
    lon, lat, z = (np.ascontiguousarray(a, dtype=np.float64) for a in (lon, lat, z))
    e = _end_elements(mesh, lon, lat, elem_end, n)
    c = constants
    if c.kz_mode == 0 and c.kz_constant > 0.0:
        if kz_nsub_const is None:
            raise ValueError("bio_apply: constant Kz > 0 needs kz_nsub_const, the sub-step counts of RW4 (int32 (ny, nx))")
        nsub = np.ascontiguousarray(kz_nsub_const, dtype=np.int32)
        if nsub.ndim != 2 or nsub.shape != tuple(np.shape(tracer_a.temp)[1:]):
            raise ValueError("bio_apply: kz_nsub_const must be int32 (ny, nx) of the mesh")
    else:
        nsub = np.zeros((1, 1), dtype=np.int32)
    z_out = np.empty(n, np.float64)
    s_out = np.empty(n, np.int8)
    r_out = np.empty(n, np.int8)
    if n == 0:
        return z_out, s_out, r_out
    dev, _ = _device_mesh(mesh)
    a = dev.arrays
    temp_col = bsoa.bio_temperature if bsoa.bio_temperature is not None else np.zeros(cap, np.float32)
    d_cols = [_pu(x) for x in (bsoa.bio_stage, bsoa.bio_cause, bsoa.bio_age_steps, bsoa.bio_stage_steps, bsoa.bio_length,
                               bsoa.bio_out_steps, temp_col)]
    d_z = _ledger.device_alloc((n,), np.float64, "parity")
    d_s = _ledger.device_alloc((n,), np.int8, "parity")
    d_r = _ledger.device_alloc((n,), np.int8, "parity")
    d_cnt = _ledger.device_alloc((1,), np.int64, "parity")
    d_cnt.copy_to_device(np.zeros(1, np.int64))
    sunrise, sunset = _B._sun_flat(sun, *np.shape(tracer_a.temp)[1:])
    if c.kz_mode == 1:
        d_kz = (_pu(np.ascontiguousarray(kz_a.kz_nsub)), _pu(np.ascontiguousarray(kz_b.kz_nsub)),
                _pu(np.ascontiguousarray(kz_a.kz).reshape(-1)), _pu(np.ascontiguousarray(kz_b.kz).reshape(-1)))
    else:                                        # constant mode never reads kz_a / kz_b
        d_nsub, d_none = _pu(nsub), _pu(np.zeros(1, np.float32))
        d_kz = (d_nsub, d_nsub, d_none, d_none)
    kernel = _context.live_kernel(_build()["_bio_apply_kernel"])
    kernel[_grid(n)](
        _pu(slots), _pu(np.ascontiguousarray(particle_id)), int(scalars.step_i), _pu(lon), _pu(lat), _pu(z),
        _pu(np.ascontiguousarray(kelp_status)), _pu(np.ascontiguousarray(failure_reason)), _pu(e.astype(np.int64)),
        a["elem_ji"], a["nlev_e"], int(dev.nx), a["zw"], a["e3b_f"], _pu(_B.t_axes_of(mesh.converted)),
        _pu(np.ascontiguousarray(tracer_a.temp)), _pu(np.ascontiguousarray(tracer_b.temp)), int(scalars.mode_end), float(scalars.alpha_end),
        float(scalars.beta_end), *d_cols,
        _pu(np.asarray(c.lethal_bounds, np.float64)), _pu(np.asarray(c.lethal_cold, np.float64)),
        _pu(np.asarray(c.lethal_warm, np.float64)), _pu(np.asarray(c.migration_bounds_steps, np.int64)),
        _pu(np.asarray(c.day_depth_m, np.float64)), _pu(np.asarray(c.night_depth_m, np.float64)), *d_kz,
        _pu(sunrise), _pu(sunset),
        float(c.dt_days), int(c.d_steps), float(c.dz_max_m), float(c.growth_c1), float(c.growth_c2),
        float(c.growth_t_thres), float(c.length_hatch_mm), float(c.length_feeding_mm), int(bool(c.beaching)),
        int(c.lethal_class_mode), int(c.migration_mode), int(scalars.day_flag), float(scalars.t_end), int(c.kz_mode),
        float(c.kz_constant),
        float(c.abs_dt_s), np.uint64(c.seed), int(np.asarray(c.lethal_bounds).shape[0]),
        int(np.asarray(c.migration_bounds_steps).shape[0]), float(c.egg_b), float(c.egg_f0), d_z, d_s, d_r, d_cnt)
    bsoa.bio_stage[...] = d_cols[0].copy_to_host()
    bsoa.bio_cause[...] = d_cols[1].copy_to_host()
    bsoa.bio_age_steps[...] = d_cols[2].copy_to_host()
    bsoa.bio_stage_steps[...] = d_cols[3].copy_to_host()
    bsoa.bio_length[...] = d_cols[4].copy_to_host()
    bsoa.bio_out_steps[...] = d_cols[5].copy_to_host()
    if bsoa.bio_temperature is not None:
        bsoa.bio_temperature[...] = d_cols[6].copy_to_host()
    return d_z.copy_to_host(), d_s.copy_to_host(), d_r.copy_to_host()


def bio_record_exit(bsoa, slots: I64, status_before: I8, status_after: I8) -> None:
    """GPU twin of ``bio_record_exit`` (MERGE_SPEC v1.83 BS6 (3))."""
    slots = np.asarray(slots, dtype=np.int64)
    before, after = np.asarray(status_before), np.asarray(status_after)
    if not (slots.shape == before.shape == after.shape) or slots.ndim != 1:
        raise ValueError("bio_record_exit: slots, status_before and status_after must be 1-D arrays of equal length")
    if slots.size and ((slots < 0) | (slots >= bsoa.capacity)).any():
        raise ValueError(f"bio_record_exit: slots outside [0, {bsoa.capacity})")
    n = int(slots.shape[0])
    if n == 0:
        return None
    d_stage, d_cause = _pu(bsoa.bio_stage), _pu(bsoa.bio_cause)
    kernel = _context.live_kernel(_build()["_bio_exit_kernel"])
    kernel[_grid(n)](_pu(slots), _pu(np.ascontiguousarray(before, np.int8)), _pu(np.ascontiguousarray(after, np.int8)),
                     d_stage, d_cause)
    bsoa.bio_stage[...] = d_stage.copy_to_host()
    bsoa.bio_cause[...] = d_cause.copy_to_host()
    return None
