# ruff: noqa: F821
# The step skeleton below is a port (operand for operand, MERGE_SPEC v1.48 FK1-FK4, FK10) of the fork's CPU RK4 step
# (src/parcels/gpu/step/_cpu.py, ``kelp_rk4_step``), which is itself a copy of KELP (CliDyn/kelp) file
# kelp/numerics/integrators.py, as installed in the oracle environment: kelp-tracker 1.1.0, git commit
# e72e3b76f5463d13eb1ee9081c89236b6356ac91. KELP's licence follows.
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
"""The step skeleton of the device kernel (MERGE_SPEC v1.48 FK1-FK11, v1.62 BH4, v1.75 GB5).

The RK4 stage loop of one slot (``_step_slot``), the status logic (``_derive_state``) and the fused step kernel
(``_kelp_step_kernel``, one argument list for the production kernel and its hook variant) stay here; the grid device
functions they call (element search ``_find`` / ``_nearest_node``, the C-grid stage interpolation ``_interp`` with the
in-kernel time blend, the vertical lookup ``_z_to_s`` / ``_s_to_z`` / ``_cell_thickness``, ``_z0``, the NumPy-semantics
helpers and the RK4 coefficients ``A1`` .. ``B3``) live in the device module (``parcels.gpu.cuda._nemo`` for the NEMO
C-grid, GB5) and are named in ``GRID_API``.

The three skeleton functions below are the SOURCE of the kernel only: they are plain Python and are compiled by
``step_kernel(nemo)``, which rebuilds each from its code object over a globals dict made of this module's names
overlaid with the device module's names (so a bare ``_interp`` resolves to the device module's function), exactly as
``scan_twin`` rebuilds a call tree over one globals dict. The kernels are cached per device module. numba's on-disk cache
index does not see globals, so the rebuilt functions' ``__qualname__`` carries a short hash of the device module's,
``_mathfn``'s and ``_rn``'s source: an edit of a device function never loads a stale cached kernel (``__name__`` is
unchanged: KernelInfo, the JIT timing keys and the PTX scan name kernels by it).

Registry hook (GB2 / GB5): ``bind_device_module(dotted_name)`` names the device module, ``device_module()`` imports it
(lazily; default ``parcels.gpu.cuda._nemo``, so this module works alone); the grid-agnostic modules (``_step``,
``_devrun``, ``_parity``) reach the grid only through here and never import the device module themselves (GB4).

Importing this module compiles nothing and creates no CUDA context (v1.53 CX2).
"""
from __future__ import annotations

import hashlib
import importlib
import types
from pathlib import Path

from numba import cuda

from . import _mathfn
from . import _rn

add, sub, mul, div, sqrt, floor = _rn.add, _rn.sub, _rn.mul, _rn.div, _rn.sqrt, _rn.floor

FMAX = 1.7976931348623157e308   # largest finite float64: abs(x) <= FMAX iff x is finite

ALIVE = 1
OUTSIDE = 3
NOT_RELEASED = 4
BEACHED = 2
INTERPOLATION_FAILED = 1
OUT_OF_BOUNDS = 2
PENDING = 1
ACTIVE = 2
RETIRED = 3

BLOCK_SIZE = 128            # FK1 module constant
MAX_CHUNK = 262_144         # v1.60 LT2, OPEN-64 (a)

# The names the skeleton's device code takes from the device module (checked by ``step_kernel``).
GRID_API = ("_find", "_nearest_node", "_interp", "_z0", "_z_to_s", "_s_to_z", "_cell_thickness", "_wrap_lon",
            "_clamp_lat", "_np_maximum", "add", "sub", "mul", "div", "sqrt", "floor", "A1", "A2", "A3", "B0", "B1",
            "B2", "B3", "MPD", "static_types", "table_types", "find_kernel_signature", "kernel_signatures",
            "scan_twin_ptx", "_find_elements_kernel")

_DEVICE_MODULE = "parcels.gpu.cuda._nemo"


def bind_device_module(dotted_name):
    """Name the grid device module the step kernel is built over (the registry's ``GridBackend.device_module``, GB2);
    nothing is imported here. Rebinding is allowed: kernels are cached per module."""
    global _DEVICE_MODULE
    if not isinstance(dotted_name, str) or not dotted_name:
        raise ValueError(f"bind_device_module: a dotted module name is required, got {dotted_name!r}")
    _DEVICE_MODULE = dotted_name


def device_module():
    """The bound grid device module (imported on first use; default ``parcels.gpu.cuda._nemo``)."""
    return importlib.import_module(_DEVICE_MODULE)


# ================================================================================ the step source (plain Python)
def _derive_state(before, after, reason):
    """derive_parcels_state (v1.12 table, parcels.kelp.run._run); -1 for a pair the KELP path never writes."""
    if before == ALIVE and after == ALIVE and reason == 0:
        return 0
    if before == ALIVE and after == OUTSIDE and reason == INTERPOLATION_FAILED:
        return 51
    if before == ALIVE and after == OUTSIDE and reason == OUT_OF_BOUNDS:
        return 60
    if before == OUTSIDE and after == OUTSIDE and (reason == INTERPOLATION_FAILED or reason == OUT_OF_BOUNDS):
        return 0
    if before == NOT_RELEASED and (after == NOT_RELEASED or after == ALIVE) and reason == 0:
        return 0
    if after == BEACHED and reason == 0:
        return 0
    return -1


# ================================================================================ the RK4 step of one slot
def _step_slot(p, eval_all, lon, lat, z, kelp_status, failure_reason, slot_state, elem,
               gh_offsets, gh_node_ids, cell_size, lon_min, lat_min, gnx, gny, wrap_lon, far_rows,
               nodes_lon, nodes_lat, node_xyz, node_to_elems, node_to_elems_count, elem_nodes,
               node_sc, elem_geom, elem_n,
               corners, elem_ji, nlev_e, nx, e2u_f, e1v_f, area_f, zw, e3b_f, kbu_f, e3u_f, kbv_f, e3v_f, nlev_raster,
               uA, uB, uN, vA, vB, vN, wA, wB, wN, outer, alpha, beta,
               sm0, sm1, sm2, sm3, sa0, sa1, sa2, sa3, sb0, sb1, sb2, sb3, dt, time_dir,
               want_diag, du, dv, dw):
    """One RK4 step of slot p (nemo_cgrid3d_step rk4, as _cpu.kelp_rk4_step); True if the slot was evaluated."""
    if want_diag:
        du[p] = 0.0
        dv[p] = 0.0
        dw[p] = 0.0
    if kelp_status[p] != ALIVE:
        return False
    if eval_all == 0 and slot_state[p] == RETIRED:
        return False
    lon0 = lon[p]
    lat0 = lat[p]
    z0 = z[p]
    # R31: non-finite start -> OUTSIDE / INTERPOLATION_FAILED, elem -1, positions unchanged, no search
    if not (abs(lon0) <= FMAX and abs(lat0) <= FMAX and abs(z0) <= FMAX):
        kelp_status[p] = OUTSIDE
        failure_reason[p] = INTERPOLATION_FAILED
        elem[p] = -1
        return True
    nn0, e0, ok0 = _find(lon0, lat0, gh_offsets, gh_node_ids, cell_size, lon_min, lat_min, gnx, gny, wrap_lon,
                         far_rows, nodes_lon, nodes_lat, node_xyz, node_to_elems, node_to_elems_count, elem_nodes,
                         node_sc, elem_geom, elem_n)
    s0 = _z_to_s(z0, e0, ok0, elem_ji, nx, nlev_raster, e3b_f, zw)
    ok = True
    # stage 1 at the start point, start element as the hint (np.where(ok0, e0, -1))
    hint0 = e0 if ok0 else -1
    U1, V1, W1, okn = _interp(lon0, lat0, s0, nn0, hint0, time_dir,
                              node_to_elems, node_to_elems_count, elem_nodes, nodes_lon, nodes_lat, elem_geom, elem_n,
                              corners, elem_ji, nlev_e, nx, e2u_f, e1v_f, area_f, zw, e3b_f, kbu_f, e3u_f, kbv_f, e3v_f,
                              uA, uB, uN, vA, vB, vN, wA, wB, wN, outer, alpha, beta, sm0, sa0, sb0)
    ok = ok and okn
    # ks = (dt * U / _z0(lat_s), dt * V / METERS_PER_DEG_LAT, dt * W)
    kl1 = div(mul(dt, U1), _z0(lat0))
    kt1 = div(mul(dt, V1), MPD)
    ks1 = mul(dt, W1)
    kl2 = 0.0
    kt2 = 0.0
    ks2 = 0.0
    kl3 = 0.0
    kt3 = 0.0
    ks3 = 0.0
    kl4 = 0.0
    kt4 = 0.0
    ks4 = 0.0
    if ok:
        # stage 2: lon0 + a[1] * k1 (masked stages of failed particles do not change any result: reverted)
        lon_s = _wrap_lon(add(lon0, mul(A1, kl1)))
        lat_s = _clamp_lat(add(lat0, mul(A1, kt1)))
        s_s = add(s0, mul(A1, ks1))
        nn = _nearest_node(lon_s, lat_s, gh_offsets, gh_node_ids, cell_size, lon_min, lat_min, gnx, gny, wrap_lon,
                           nodes_lon, node_sc, node_xyz, far_rows)
        U, V, W, okn = _interp(lon_s, lat_s, s_s, nn, -1, time_dir,
                               node_to_elems, node_to_elems_count, elem_nodes, nodes_lon, nodes_lat, elem_geom,
                               elem_n, corners,
                               elem_ji, nlev_e, nx, e2u_f, e1v_f, area_f, zw, e3b_f, kbu_f, e3u_f, kbv_f, e3v_f,
                               uA, uB, uN, vA, vB, vN, wA, wB, wN, outer, alpha, beta, sm1, sa1, sb1)
        ok = ok and okn
        kl2 = div(mul(dt, U), _z0(lat_s))
        kt2 = div(mul(dt, V), MPD)
        ks2 = mul(dt, W)
    if ok:
        lon_s = _wrap_lon(add(lon0, mul(A2, kl2)))
        lat_s = _clamp_lat(add(lat0, mul(A2, kt2)))
        s_s = add(s0, mul(A2, ks2))
        nn = _nearest_node(lon_s, lat_s, gh_offsets, gh_node_ids, cell_size, lon_min, lat_min, gnx, gny, wrap_lon,
                           nodes_lon, node_sc, node_xyz, far_rows)
        U, V, W, okn = _interp(lon_s, lat_s, s_s, nn, -1, time_dir,
                               node_to_elems, node_to_elems_count, elem_nodes, nodes_lon, nodes_lat, elem_geom,
                               elem_n, corners,
                               elem_ji, nlev_e, nx, e2u_f, e1v_f, area_f, zw, e3b_f, kbu_f, e3u_f, kbv_f, e3v_f,
                               uA, uB, uN, vA, vB, vN, wA, wB, wN, outer, alpha, beta, sm2, sa2, sb2)
        ok = ok and okn
        kl3 = div(mul(dt, U), _z0(lat_s))
        kt3 = div(mul(dt, V), MPD)
        ks3 = mul(dt, W)
    if ok:
        lon_s = _wrap_lon(add(lon0, mul(A3, kl3)))
        lat_s = _clamp_lat(add(lat0, mul(A3, kt3)))
        s_s = add(s0, mul(A3, ks3))
        nn = _nearest_node(lon_s, lat_s, gh_offsets, gh_node_ids, cell_size, lon_min, lat_min, gnx, gny, wrap_lon,
                           nodes_lon, node_sc, node_xyz, far_rows)
        U, V, W, okn = _interp(lon_s, lat_s, s_s, nn, -1, time_dir,
                               node_to_elems, node_to_elems_count, elem_nodes, nodes_lon, nodes_lat, elem_geom,
                               elem_n, corners,
                               elem_ji, nlev_e, nx, e2u_f, e1v_f, area_f, zw, e3b_f, kbu_f, e3u_f, kbv_f, e3v_f,
                               uA, uB, uN, vA, vB, vN, wA, wB, wN, outer, alpha, beta, sm3, sa3, sb3)
        ok = ok and okn
        kl4 = div(mul(dt, U), _z0(lat_s))
        kt4 = div(mul(dt, V), MPD)
        ks4 = mul(dt, W)
    # w diagnostic: first-stage ds/dt times the start cell's thickness at floor(s0)
    kd, e3d = _cell_thickness(e0, ok0, int(floor(s0)), elem_ji, nx, nlev_raster, e3b_f, zw)
    if want_diag:
        du[p] = U1
        dv[p] = V1
        dw[p] = mul(W1, e3d)
    if not ok:
        # a stage point in no element: INTERPOLATION_FAILED, position reverted bit for bit
        kelp_status[p] = OUTSIDE
        failure_reason[p] = INTERPOLATION_FAILED
        return True
    # d = sum(bn * k[c] for bn, k in zip(b, ks)): Python sum starts from the integer 0 (+0.0)
    d_lon = add(add(add(add(0.0, mul(B0, kl1)), mul(B1, kl2)), mul(B2, kl3)), mul(B3, kl4))
    d_lat = add(add(add(add(0.0, mul(B0, kt1)), mul(B1, kt2)), mul(B2, kt3)), mul(B3, kt4))
    d_s = add(add(add(add(0.0, mul(B0, ks1)), mul(B1, ks2)), mul(B2, ks3)), mul(B3, ks4))
    lon_n = _wrap_lon(add(lon0, d_lon))
    lat_n = _clamp_lat(add(lat0, d_lat))
    s_n = _np_maximum(add(s0, d_s), 0.0)
    nn1, e1, in_dom = _find(lon_n, lat_n, gh_offsets, gh_node_ids, cell_size, lon_min, lat_min, gnx, gny, wrap_lon,
                            far_rows, nodes_lon, nodes_lat, node_xyz, node_to_elems, node_to_elems_count, elem_nodes,
                            node_sc, elem_geom, elem_n)
    if not in_dom:
        # all stages inside, end point in no element: OUT_OF_BOUNDS, reverted
        kelp_status[p] = OUTSIDE
        failure_reason[p] = OUT_OF_BOUNDS
        return True
    if s_n == s0:
        z_n = z0
    else:
        z_n = _s_to_z(s_n, e1, in_dom, elem_ji, nx, nlev_raster, e3b_f, zw)
    lon[p] = lon_n
    lat[p] = lat_n
    z[p] = z_n
    return True


# ================================================================================ the fused step kernel (FK1, BH4)
# One argument list for the production kernel and its hook variants (BH4: the hook never extends it).
def _kelp_step_kernel(launch_list, list_offset, n_launch, eval_all, write_state, step_i,
                      particle_id, lon, lat, z, kelp_status, failure_reason, slot_state, elem, state,
                      gh_offsets, gh_node_ids, cell_size, lon_min, lat_min, gnx, gny, wrap_lon, far_rows,
                      nodes_lon, nodes_lat, node_xyz, node_to_elems, node_to_elems_count, elem_nodes,
                      node_sc, elem_geom, elem_n,
                      corners, elem_ji, nlev_e, nx, e2u_f, e1v_f, area_f, zw, e3b_f, kbu_f, e3u_f, kbv_f, e3v_f,
                      nlev_raster, uA, uB, uN, vA, vB, vN, wA, wB, wN, outer, alpha, beta,
                      sm0, sm1, sm2, sm3, sa0, sa1, sa2, sa3, sb0, sb1, sb2, sb3, dt, time_dir,
                      want_diag, du, dv, dw):
    t = cuda.grid(1)
    if t >= n_launch:
        return
    p = launch_list[list_offset + t]
    before = kelp_status[p]
    _step_slot(p, eval_all, lon, lat, z, kelp_status, failure_reason, slot_state, elem,
               gh_offsets, gh_node_ids, cell_size, lon_min, lat_min, gnx, gny, wrap_lon, far_rows,
               nodes_lon, nodes_lat, node_xyz, node_to_elems, node_to_elems_count, elem_nodes,
               node_sc, elem_geom, elem_n,
               corners, elem_ji, nlev_e, nx, e2u_f, e1v_f, area_f, zw, e3b_f, kbu_f, e3u_f, kbv_f, e3v_f, nlev_raster,
               uA, uB, uN, vA, vB, vN, wA, wB, wN, outer, alpha, beta,
               sm0, sm1, sm2, sm3, sa0, sa1, sa2, sa3, sb0, sb1, sb2, sb3, dt, time_dir,
               want_diag, du, dv, dw)
    if write_state != 0 and (slot_state[p] == PENDING or slot_state[p] == ACTIVE):
        state[p] = _derive_state(before, kelp_status[p], failure_reason[p])


def _kelp_step_kernel_hooked(launch_list, list_offset, n_launch, eval_all, write_state, step_i,
                             particle_id, lon, lat, z, kelp_status, failure_reason, slot_state, elem, state,
                             gh_offsets, gh_node_ids, cell_size, lon_min, lat_min, gnx, gny, wrap_lon, far_rows,
                             nodes_lon, nodes_lat, node_xyz, node_to_elems, node_to_elems_count, elem_nodes,
                             node_sc, elem_geom, elem_n,
                             corners, elem_ji, nlev_e, nx, e2u_f, e1v_f, area_f, zw, e3b_f, kbu_f, e3u_f, kbv_f,
                             e3v_f, nlev_raster, uA, uB, uN, vA, vB, vN, wA, wB, wN, outer, alpha, beta,
                             sm0, sm1, sm2, sm3, sa0, sa1, sa2, sa3, sb0, sb1, sb2, sb3, dt, time_dir,
                             want_diag, du, dv, dw):
    """The hook variant's source (BH4): compiled only by ``hooked_kernel`` with ``_bio_hook`` bound in its globals."""
    t = cuda.grid(1)
    if t >= n_launch:
        return
    p = launch_list[list_offset + t]
    before = kelp_status[p]
    evaluated = _step_slot(p, eval_all, lon, lat, z, kelp_status, failure_reason, slot_state, elem,
                           gh_offsets, gh_node_ids, cell_size, lon_min, lat_min, gnx, gny, wrap_lon, far_rows,
                           nodes_lon, nodes_lat, node_xyz, node_to_elems, node_to_elems_count, elem_nodes,
                           node_sc, elem_geom, elem_n,
                           corners, elem_ji, nlev_e, nx, e2u_f, e1v_f, area_f, zw, e3b_f, kbu_f, e3u_f, kbv_f,
                           e3v_f, nlev_raster, uA, uB, uN, vA, vB, vN, wA, wB, wN, outer, alpha, beta,
                           sm0, sm1, sm2, sm3, sa0, sa1, sa2, sa3, sb0, sb1, sb2, sb3, dt, time_dir,
                           want_diag, du, dv, dw)
    if evaluated and kelp_status[p] == ALIVE:
        z_new, status_new, reason_new = _bio_hook(p, particle_id[p], step_i, lon[p], lat[p], z[p],  # noqa: F821
                                                  kelp_status[p], failure_reason[p])
        z[p] = z_new
        kelp_status[p] = status_new
        failure_reason[p] = reason_new
    if write_state != 0 and (slot_state[p] == PENDING or slot_state[p] == ACTIVE):
        state[p] = _derive_state(before, kelp_status[p], failure_reason[p])


# ================================================================================ the kernel factory (GB5)
_BUILT: dict = {}           # device module name -> (module, globals dict, cache tag, step kernel dispatcher)
_HOOKED: dict = {}


def _cache_tag(nemo):
    """Short hash of the sources the compiled step kernel depends on besides this file (the device module, ``_mathfn``,
    ``_rn``): numba's cache index keys a function by its file and qualname, not by its globals."""
    h = hashlib.sha1()
    for mod in (nemo, _mathfn, _rn):
        h.update(Path(mod.__file__).read_bytes())
    return h.hexdigest()[:10]


def _globals_for(nemo):
    missing = [n for n in GRID_API if not hasattr(nemo, n)]
    if missing:
        raise ValueError(f"step_kernel: the device module {nemo.__name__!r} does not define {missing} (GRID_API)")
    g = dict(globals())
    g.update((k, v) for k, v in vars(nemo).items() if not (k.startswith("__") and k.endswith("__")))
    return g


def _rebuilt(src, g, tag):
    """A copy of the plain function ``src`` over the globals ``g``; the qualname carries the cache tag."""
    fn = types.FunctionType(src.__code__, g, src.__name__, src.__defaults__, src.__closure__)
    fn.__qualname__ = f"{src.__qualname__}__{tag}"
    return fn


def step_kernel(nemo=None):
    """The step kernel dispatcher built over the device module ``nemo`` (default: the bound one), cached per module.
    Compiles nothing and creates no context (CX2); the dispatcher compiles at its first launch."""
    nemo = device_module() if nemo is None else nemo
    b = _BUILT.get(nemo.__name__)
    if b is not None and b[0] is nemo:
        return b[3]
    g = _globals_for(nemo)
    tag = _cache_tag(nemo)
    g["_derive_state"] = cuda.jit(device=True, fastmath=False, lto=False, cache=True)(_rebuilt(_derive_state, g, tag))
    g["_step_slot"] = cuda.jit(device=True, fastmath=False, lto=False, cache=True)(_rebuilt(_step_slot, g, tag))
    kernel = cuda.jit(fastmath=False, lto=False, cache=True)(_rebuilt(_kelp_step_kernel, g, tag))
    g["_kelp_step_kernel"] = kernel
    _BUILT[nemo.__name__] = (nemo, g, tag, kernel)
    return kernel


def _null_cache(disp):
    """A per-process variant (hook kernel, scan twin) must never be loaded from or saved to the on-disk cache under
    the name of another variant compiled from the same source lines."""
    from . import _twin

    return _twin.null_cache(disp)


def hooked_kernel(bio_hook, nemo=None):
    """BH4: the step kernel variant calling ``bio_hook`` (a cuda.jit(device=True) function), cached per hook and device
    module."""
    nemo = device_module() if nemo is None else nemo
    step_kernel(nemo)
    key = (id(bio_hook), nemo.__name__)
    k = _HOOKED.get(key)
    if k is not None and k[0] is bio_hook:
        return k[1]
    g = dict(_BUILT[nemo.__name__][1])
    g["_bio_hook"] = bio_hook
    src = _kelp_step_kernel_hooked
    fn = types.FunctionType(src.__code__, g, "_kelp_step_kernel_hooked", src.__defaults__, src.__closure__)
    disp = _null_cache(cuda.jit(fastmath=False, lto=False, cache=True)(fn))
    _HOOKED[key] = (bio_hook, disp)
    return disp


# ================================================================================ signatures and the scan twin (FK11)
def step_kernel_signature(record_dtype, nemo=None):
    """Argument types of the step kernel for float64 (parity API) or float32 (run path) u, v records; w is
    float64 on both (OPEN-53). The grid statics are the device module's search statics, its PW5 tables
    (``table_types``) and its C-grid statics, in that order."""
    from numba import types as nt
    i1, u1, i4, i8, f8 = nt.int8, nt.uint8, nt.int32, nt.int64, nt.float64
    nemo = device_module() if nemo is None else nemo
    rec = nt.float64 if record_dtype == "float64" else nt.float32
    search, cgrid = nemo.static_types()
    search = search + nemo.table_types()
    head = (_arr(i4), i8, i8, i8, i8, i8, _arr(i8), _arr(f8), _arr(f8), _arr(f8), _arr(i1), _arr(i1), _arr(u1),
            _arr(i4), _arr(i4))
    recs = (_arr(rec),) * 6 + (_arr(f8),) * 3
    scal = (i8, f8, f8) + (i8,) * 4 + (f8,) * 8 + (f8, f8)
    diag = (nt.boolean, _arr(f8), _arr(f8), _arr(f8))
    return head + search + cgrid + recs + scal + diag


def _arr(dt, nd=1):
    from numba import types as nt
    return nt.Array(dt, nd, "C")


def skeleton_unit():
    """The twin builder's unit of this module (``_twin.twin_ptx``): (this module's globals, [(name, plain source
    function, is_device)]) of the step skeleton."""
    import sys

    me = sys.modules[__name__]
    return dict(vars(me)), [("_derive_state", _derive_state, True), ("_step_slot", _step_slot, True),
                            ("_kelp_step_kernel", _kelp_step_kernel, False)]


def scan_twin_ptx(kernel_name, argtypes):
    """FK11 (1): the PTX of the step kernel compiled from the same source and the options of its production dispatcher
    (AC1, MM1), with every ``_mathfn`` wrapper replaced by an external device function (``cuda.declare_device``, no body),
    so no libdevice transcendental body enters the text. The device module's device functions and the skeleton's are
    rebuilt from their code objects over one twin globals dict (``_twin.twin_ptx``); the ``_rn`` helpers are kept
    (their libdevice bodies are the rounded instructions the scan must see)."""
    from . import _twin

    if kernel_name != "_kelp_step_kernel":
        raise ValueError(f"scan_twin_ptx: {kernel_name!r} is not a kernel of {__name__}")
    nemo = device_module()
    return _twin.twin_ptx(kernel_name, argtypes, step_kernel(nemo), [_twin.dispatcher_unit(nemo), skeleton_unit()])
