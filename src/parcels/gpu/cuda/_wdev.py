# The device functions below are a port (operand for operand, MERGE_SPEC v1.5 W2-W11, v1.17 M5, M6) of the fork's
# CPU W field (src/parcels/gpu/_wfield.py), whose continuity integral is reimplemented from KELP (CliDyn/kelp), file
# kelp/readers/nemo/_vertical.py, lines 74-151 (``nemo_cgrid_w_from_continuity``), as installed in the oracle
# environment: kelp-tracker 1.1.0, git commit e72e3b76f5463d13eb1ee9081c89236b6356ac91. KELP's licence follows.
#
# BSD 3-Clause License
#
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
"""The seam W on the device: continuity W, the surface fix and the file W (MERGE_SPEC v1.47 DM3; v1.5 W1-W11;
v1.17 M5, M6; v1.48 FK9-FK11).

One thread per (j, i) column (M5): the column device functions below hold the whole arithmetic of a column, every
float64 operation through the ``_rn`` helpers (FK10), in the CPU's order (``parcels.gpu._wfield``):

- ``w_continuity_column``: div = (flux_u + flux_v) - flux_u[i-1] - flux_v[j-1]; div *= (k < nlev); the reverse
  sequential sum c[K-1] = div[K-1], c[k] = c[k+1] + div[k]; then ONE division c[k] / area per point; w[K] = 0.
- ``w_file_column``: w = -float64(w_up) with NaN -> 0.0 before the negation (so -0.0), w[K] = 0, 0.0 at k >= nlev.
- ``w_mask_column``: w = 0.0 at k >= nlev, else w_cont (the CONTINUITY branch of ``w_at_seam``).
- ``surface_fix_column`` / ``surface_fix_column_inplace``: correction[k] = ((H - d[k]) / H) * w[0] at k <= nlev of
  a wet column, else 0.0; w_fixed = w - correction at wet columns, 0.0 on land.

The run path (``load_record``, P4-B2c) calls the same column functions inside its W kernel (DM3 last sentence): e.g.
``w_continuity_column(j, i, flux_u, flux_v, area, nlev, w)`` then, for FIXW, ``surface_fix_column_inplace(j, i, w, d,
H, nlev)``; or ``w_file_column`` then ``surface_fix_column_inplace``. ``nlev`` is int32 on the device (the host
clips it to [-1, K+1] first, which keeps every comparison k < nlev / k >= nlev / k <= nlev / nlev > 0 of k in 0..K).

Importing this module compiles nothing and creates no CUDA context (v1.53 CX2).
"""
from __future__ import annotations

import importlib
import types
import weakref

import numpy as np
from numba import cuda
from numba import float64 as M_F64

from . import _mathfn as M  # noqa: F401  (rebound by the scan twin; the W code calls no transcendental)
from . import _rn

add, sub, mul, div = _rn.add, _rn.sub, _rn.mul, _rn.div

BLOCK_SIZE = 128


# ================================================================================ column device functions
@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def w_continuity_column(j, i, flux_u, flux_v, area, nlev, w):
    """KELP's continuity W of column (j, i) into w[:, j, i] (v1.5 W2; _wfield.w_from_continuity)."""
    K = flux_u.shape[0]
    nl = nlev[j, i]
    a = area[j, i]
    c = 0.0
    for kk in range(K):
        k = K - 1 - kk
        dv = add(flux_u[k, j, i], flux_v[k, j, i])          # div = flux_u + flux_v
        if i >= 1:
            dv = sub(dv, flux_u[k, j, i - 1])               # div[:, :, 1:] -= flux_u[:, :, :-1]
        if j >= 1:
            dv = sub(dv, flux_v[k, j - 1, i])               # div[:, 1:, :] -= flux_v[:, :-1, :]
        m = 0.0
        if k < nl:
            m = 1.0
        dv = mul(dv, m)                                     # div *= (k < nlev)  (bool -> 1.0 / 0.0)
        if kk == 0:
            c = dv                                          # np.cumsum(div[::-1])[0] = div[K-1]
        else:
            c = add(c, dv)                                  # c[k] = c[k+1] + div[k]
        w[k, j, i] = div(c, a)                              # one division per point
    w[K, j, i] = 0.0


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def w_mask_column(j, i, w_cont, nlev, w):
    """CONTINUITY branch of w_at_seam: w = np.where(k >= nlev, 0.0, w_cont)."""
    K1 = w.shape[0]
    nl = nlev[j, i]
    for k in range(K1):
        if k >= nl:
            w[k, j, i] = 0.0
        else:
            w[k, j, i] = w_cont[k, j, i]


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def w_file_column(j, i, w_up, nlev, w):
    """FILE branch of w_at_seam (v1.5 W3): w[:-1] = -np.where(isnan(w_up), 0.0, float64(w_up)), w[K] = 0, then
    np.where(k >= nlev, 0.0, w). The widening is exact (cvt.f64.f32); the negation is mul(x, -1.0), exact, so that no
    float32 negation or comparison can be formed from the widened value; NaN -> 0.0 -> -0.0 as on the CPU."""
    K = w_up.shape[0]
    nl = nlev[j, i]
    for k in range(K):
        x = mul(M_F64(w_up[k, j, i]), -1.0)                # -float64(w_up)
        if x != x:
            x = -0.0                                        # -(0.0) of a NaN input
        if k >= nl:
            x = 0.0
        w[k, j, i] = x
    w[K, j, i] = 0.0


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _fix_correction(Hs, dk, w0):
    """((H - d) / H) * w(0) (v1.5 W5), three roundings in this order."""
    return mul(div(sub(Hs, dk), Hs), w0)


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def surface_fix_column(j, i, w, d, H, nlev, w_fixed, corr):
    """_wfield.surface_fix of column (j, i): corr = where(k <= nlev & wet, ((Hs - d) / Hs) * w[0], 0.0),
    w_fixed = where(wet, w - corr, 0.0), Hs = H at wet columns."""
    K1 = w.shape[0]
    nl = nlev[j, i]
    wet = nl > 0
    w0 = w[0, j, i]
    Hs = 1.0
    if wet:
        Hs = H[j, i]
    for k in range(K1):
        c = 0.0
        if wet and k <= nl:
            c = _fix_correction(Hs, d[k, j, i], w0)
        corr[k, j, i] = c
        if wet:
            w_fixed[k, j, i] = sub(w[k, j, i], c)
        else:
            w_fixed[k, j, i] = 0.0


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def surface_fix_column_inplace(j, i, w, d, H, nlev):
    """surface_fix(w, d, H, nlev)[0] of column (j, i), written over w[:, j, i] (w[0] is read first)."""
    K1 = w.shape[0]
    nl = nlev[j, i]
    wet = nl > 0
    w0 = w[0, j, i]
    Hs = 1.0
    if wet:
        Hs = H[j, i]
    for k in range(K1):
        if wet:
            c = 0.0
            if k <= nl:
                c = _fix_correction(Hs, d[k, j, i], w0)
            w[k, j, i] = sub(w[k, j, i], c)
        else:
            w[k, j, i] = 0.0


# ================================================================================ kernels (one thread per column)
@cuda.jit(fastmath=False, lto=False, cache=True)
def _w_continuity_kernel(flux_u, flux_v, area, nlev, w):
    t = cuda.grid(1)
    nx = area.shape[1]
    if t >= area.shape[0] * nx:
        return
    w_continuity_column(t // nx, t % nx, flux_u, flux_v, area, nlev, w)


@cuda.jit(fastmath=False, lto=False, cache=True)
def _w_surface_fix_kernel(w, d, H, nlev, w_fixed, corr):
    t = cuda.grid(1)
    nx = H.shape[1]
    if t >= H.shape[0] * nx:
        return
    surface_fix_column(t // nx, t % nx, w, d, H, nlev, w_fixed, corr)


@cuda.jit(fastmath=False, lto=False, cache=True)
def _w_seam_continuity_kernel(w_cont, d, H, nlev, fixw, w):
    t = cuda.grid(1)
    nx = H.shape[1]
    if t >= H.shape[0] * nx:
        return
    j = t // nx
    i = t % nx
    w_mask_column(j, i, w_cont, nlev, w)
    if fixw != 0:
        surface_fix_column_inplace(j, i, w, d, H, nlev)


@cuda.jit(fastmath=False, lto=False, cache=True)
def _w_seam_file_kernel(w_up, d, H, nlev, fixw, w):
    t = cuda.grid(1)
    nx = H.shape[1]
    if t >= H.shape[0] * nx:
        return
    j = t // nx
    i = t % nx
    w_file_column(j, i, w_up, nlev, w)
    if fixw != 0:
        surface_fix_column_inplace(j, i, w, d, H, nlev)


# ================================================================================ signatures (FK11 (1))
def _arr(dt, nd):
    from numba import types as nt
    return nt.Array(dt, nd, "C")


def kernel_signatures():
    """{kernel name: (argument types,)} of the W kernels as the host functions below launch them."""
    from numba import types as nt
    f8, f4, i4, i8 = nt.float64, nt.float32, nt.int32, nt.int64
    a3, a2, n2 = _arr(f8, 3), _arr(f8, 2), _arr(i4, 2)
    return {
        "_w_continuity_kernel": ((a3, a3, a2, n2, a3),),
        "_w_surface_fix_kernel": ((a3, a3, a2, n2, a3, a3),),
        "_w_seam_continuity_kernel": ((a3, a3, a2, n2, i8, a3),),
        "_w_seam_file_kernel": ((_arr(f4, 3), a3, a2, n2, i8, a3),),
    }


def scan_twin_ptx(kernel_name, argtypes):
    """FK11 (1) for this module's kernels: the same rebuild as ``_kernels.scan_twin_ptx`` (every device function of
    this module recompiled over one twin globals dict whose ``M`` is the external-declaration twin of ``_mathfn``)."""
    return _twin_ptx(globals(), __name__, kernel_name, argtypes)


def _twin_ptx(module_globals, module_name, kernel_name, argtypes):
    from numba.cuda.dispatcher import CUDADispatcher

    from . import _context
    from . import _kernels as _K

    _context.ensure_live_context()
    twin_m = types.ModuleType("parcels_gpu_cuda_mathfn_twin")
    for name, sig in _K._TWIN_EXTERNALS:
        setattr(twin_m, name, cuda.declare_device(f"parcels_twin_ext_{name}", sig))
    g = dict(module_globals)
    g["M"] = twin_m
    kernel_fn = None
    for name, obj in list(module_globals.items()):
        if not isinstance(obj, CUDADispatcher) or getattr(obj.py_func, "__module__", None) != module_name:
            continue
        f = obj.py_func
        fn = types.FunctionType(f.__code__, g, f.__name__, f.__defaults__, f.__closure__)
        if obj.targetoptions.get("device"):
            g[name] = _K._null_cache(cuda.jit(device=True, fastmath=False, lto=False, cache=True)(fn))
        elif name == kernel_name:
            kernel_fn = fn
    if kernel_fn is None:
        raise ValueError(f"scan_twin_ptx: {kernel_name!r} is not a kernel of {module_name}")
    ptx, _resty = cuda.compile_ptx(kernel_fn, tuple(argtypes), device=False, fastmath=False)
    return ptx


# ================================================================================ host side (DM3, W9 refusals)
def _cpu():
    # the CPU W module (host checks, WSource / WSurface); loaded by name, outside the G4.3 scan's import closure
    return importlib.import_module("parcels.gpu._wfield")


def _nlev_device_values(nlev, K):
    """nlev as int32 for the kernels, clipped to [-1, K + 1]: every comparison with k in 0..K is unchanged."""
    return np.ascontiguousarray(np.clip(nlev.astype(np.int64), -1, K + 1).astype(np.int32))


def _grid(n):
    return ((n + BLOCK_SIZE - 1) // BLOCK_SIZE, BLOCK_SIZE)


_BOUND: dict = {}


def live_kernel(disp):
    """``disp`` ready to launch in the current context. numba-cuda caches a kernel's loaded CUfunction per device id
    (``CUDACodeLibrary._cufunc_cache``), not per context: after ``numba.cuda.close()`` in this process (the test
    harness closes the parent's context before a child process, CX5) the next context gets the old, unloaded
    function and the launch fails with CUDA_ERROR_INVALID_HANDLE. When the current context is not the one this
    dispatcher was last launched in, its cached functions are dropped, so the module is loaded again."""
    from numba import cuda

    from . import _context

    _context.ensure_live_context()
    ctx = cuda.current_context()
    ref = _BOUND.get(id(disp))
    seen = ref() if callable(ref) else ref
    if seen is not ctx:
        for ov in list(disp.overloads.values()):
            lib = getattr(ov, "_codelibrary", None)
            cache = getattr(lib, "_cufunc_cache", None)
            if cache:
                cache.clear()
            # the cached cuda.core ObjectCode keeps the library it loaded into the closed context (using it
            # segfaults): replace it by a new ObjectCode of the same bytes, which loads into the current context
            cubins = getattr(lib, "_cubin_cache", None)
            for cc, oc in list((cubins or {}).items()):
                kind = getattr(oc, "code_type", None)
                make = getattr(type(oc), f"from_{kind}", None) if isinstance(kind, str) else None
                if make is not None:
                    cubins[cc] = make(oc.code, name=oc.name, symbol_mapping=oc.symbol_mapping)
        try:
            _BOUND[id(disp)] = weakref.ref(ctx)
        except TypeError:                   # pragma: no cover - a context object without weakref support
            _BOUND[id(disp)] = ctx
    return disp


def _upload(a):
    from . import _ledger
    a = np.ascontiguousarray(a)
    d = _ledger.device_alloc(a.shape, a.dtype, "parity")          # booked H2D copy, bit for bit (as _parity.upload)
    d.copy_to_device(a)
    return d


def _alloc(shape):
    from . import _ledger
    return _ledger.device_alloc(shape, np.float64, "parity")


def w_from_continuity(flux_u, flux_v, area, nlev):
    W = _cpu()
    flux_u, flux_v = np.asarray(flux_u), np.asarray(flux_v)
    area, nlev = np.asarray(area), np.asarray(nlev)
    W._need_f64(flux_u=flux_u, flux_v=flux_v, area=area)          # W9, before any launch
    W._need_int(nlev=nlev)
    if flux_u.ndim != 3 or flux_u.shape != flux_v.shape:
        raise ValueError(f"flux_u {flux_u.shape} and flux_v {flux_v.shape} must be equal (K, ny, nx)")
    if area.shape != flux_u.shape[1:] or nlev.shape != flux_u.shape[1:]:
        raise ValueError(f"area {area.shape} and nlev {nlev.shape} must be (ny, nx) = {flux_u.shape[1:]}")
    K, ny, nx = flux_u.shape
    out = np.zeros((K + 1, ny, nx))
    if K == 0 or ny * nx == 0:
        return out
    d_w = _alloc(out.shape)
    live_kernel(_w_continuity_kernel)[_grid(ny * nx)](_upload(flux_u), _upload(flux_v), _upload(area),
                                         _upload(_nlev_device_values(nlev, K)), d_w)
    return d_w.copy_to_host()


def _check_fix_inputs(W, w, d, H, nlev):
    """surface_fix's refusals (shapes, nlev range, d[nlev] == H, d[0] == 0.0, H > 0 at wet columns), host side."""
    if w.ndim != 3 or d.shape != w.shape or H.shape != w.shape[1:] or nlev.shape != w.shape[1:]:
        raise ValueError(f"shapes: w {w.shape}, d {d.shape}, H {H.shape}, nlev {nlev.shape}; need (K+1, ny, nx) x2 and "
                         "(ny, nx) x2")
    K1 = w.shape[0]
    if (nlev < 0).any() or (nlev > K1 - 1).any():
        raise ValueError("nlev outside 0..K")
    wet = nlev > 0
    jj, ii = np.nonzero(wet)
    nl = nlev[wet].astype(np.int64)
    bad_floor = d[nl, jj, ii] != H[wet]
    if bad_floor.any():
        raise ValueError(f"d[nlev] != H at {int(bad_floor.sum())} wet columns: the floor is not the true floor "
                         "(use interface_depth / column_depth)")
    bad_top = d[0][wet] != 0.0
    if bad_top.any():
        raise ValueError(f"d[0] != 0.0 at {int(bad_top.sum())} wet columns")
    if not (H[wet] > 0.0).all():
        raise ValueError("H must be > 0 at wet columns")


def surface_fix(w, d, H, nlev):
    W = _cpu()
    w, d, H, nlev = np.asarray(w), np.asarray(d), np.asarray(H), np.asarray(nlev)
    W._need_f64(w=w, d=d, H=H)                                    # W9, before any launch
    W._need_int(nlev=nlev)
    _check_fix_inputs(W, w, d, H, nlev)
    K1, ny, nx = w.shape
    if ny * nx == 0:
        return np.zeros(w.shape), np.zeros(w.shape)
    d_wf, d_c = _alloc(w.shape), _alloc(w.shape)
    live_kernel(_w_surface_fix_kernel)[_grid(ny * nx)](_upload(w), _upload(d), _upload(H),
                                          _upload(_nlev_device_values(nlev, K1 - 1)), d_wf, d_c)
    return d_wf.copy_to_host(), d_c.copy_to_host()


def w_at_seam(w_cont, w_file_up, source, surface, d, H, nlev):
    W = _cpu()
    if not isinstance(source, W.WSource) or not isinstance(surface, W.WSurface):
        raise ValueError(f"source {source!r} / surface {surface!r} must be WSource / WSurface members")
    d, H, nlev = np.asarray(d), np.asarray(H), np.asarray(nlev)
    W._need_f64(d=d, H=H)                                         # W9
    W._need_int(nlev=nlev)
    K1 = d.shape[0] if d.ndim >= 1 else 0
    shape = (K1,) + nlev.shape
    if d.shape != shape or H.shape != nlev.shape or nlev.ndim != 2:
        raise ValueError(f"d {d.shape}, H {H.shape}, nlev {nlev.shape}: need (K+1, ny, nx), (ny, nx), (ny, nx)")
    if source is W.WSource.CONTINUITY:
        if w_cont is None or w_file_up is not None:
            raise ValueError("source CONTINUITY needs w_cont and no w_file_up")
        src = np.asarray(w_cont)
        W._need_f64(w_cont=src)                                   # W9
        if src.shape != shape:
            raise ValueError(f"w_cont {src.shape}, expected {shape}")
        kernel = _w_seam_continuity_kernel
    else:
        if w_file_up is None or w_cont is not None:
            raise ValueError("source FILE needs w_file_up and no w_cont")
        src = np.asarray(w_file_up)
        # the device widens the stored float32 file value exactly once (v1.5 W3; the GPU signature's F32): a float64
        # file W is refused here, before any launch (frozen test test_g41_wfield, refusals)
        if src.dtype != np.float32:
            raise ValueError(f"w_file_up must be float32 (the stored file W, widened on the device), got {src.dtype}")
        if src.shape != (K1 - 1,) + nlev.shape:
            raise ValueError(f"w_file_up must be {(K1 - 1,) + nlev.shape}, got {src.shape}")
        kernel = _w_seam_file_kernel
    fixw = surface is W.WSurface.FIXW
    if fixw:
        _check_fix_inputs(W, _ShapeOnly(shape), d, H, nlev)
    ny, nx = nlev.shape
    if K1 == 0 or ny * nx == 0:
        return np.zeros(shape)
    d_w = _alloc(shape)
    live_kernel(kernel)[_grid(ny * nx)](_upload(src), _upload(d), _upload(H), _upload(_nlev_device_values(nlev, K1 - 1)),
                           1 if fixw else 0, d_w)
    return d_w.copy_to_host()


class _ShapeOnly:
    """Stands for the seam w in surface_fix's input checks, which read only its shape."""

    def __init__(self, shape):
        self.shape = tuple(shape)
        self.ndim = len(self.shape)
