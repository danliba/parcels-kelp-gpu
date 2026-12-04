# The host side below drives device functions that are a port (operand for operand, MERGE_SPEC v1.5 W2-W11, v1.17 M5, M6)
# of the fork's CPU W field (src/parcels/gpu/_wfield.py), whose continuity integral is reimplemented from KELP
# (CliDyn/kelp), file kelp/readers/nemo/_vertical.py, lines 74-151 (``nemo_cgrid_w_from_continuity``), as installed in the
# oracle environment: kelp-tracker 1.1.0, git commit e72e3b76f5463d13eb1ee9081c89236b6356ac91. The device functions moved
# to ``parcels.gpu.cuda._nemo`` (GB5), which carries the same licence; it is kept here with the host code derived from
# the same file. KELP's licence follows.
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
"""The seam W on the device, host side (MERGE_SPEC v1.47 DM3; v1.5 W1-W11; v1.17 M5, M6; v1.75 GB5).

The column device functions and the W kernels (``_w_continuity_kernel``, ``_w_surface_fix_kernel``,
``_w_seam_continuity_kernel``, ``_w_seam_file_kernel``, ``_w_record_kernel``) are in ``parcels.gpu.cuda._nemo`` (GB5,
D-180 C (a)); this module holds what runs on the host: the W9 refusals and shape checks, the uploads, the launches
(``w_from_continuity``, ``surface_fix``, ``w_at_seam``), the record statics check and launch (``check_record_statics``,
``launch_record_w``, RT5 / RT9), and ``_twin_ptx``, the scan twin builder of the device modules that have no kernel
module of their own (``_rngdev``).

``_nemo`` is imported on first use, not when this module is imported (so importing ``_step`` loads no grid module).

Importing this module compiles nothing and creates no CUDA context (v1.53 CX2).
"""
from __future__ import annotations

import importlib

import numpy as np

BLOCK_SIZE = 128


def _nemo():
    """The grid device module holding the W kernels (``parcels.gpu.cuda._nemo``)."""
    from . import _nemo as nemo

    return nemo


def _twin_ptx(module_globals, module_name, kernel_name, argtypes):
    """The scan twin of one kernel of ``module_name`` (see ``_twin.twin_ptx``); the kernel is compiled with the options
    of its production dispatcher (AC1, MM1)."""
    import sys

    from . import _twin

    prod = module_globals.get(kernel_name)
    if prod is None or not hasattr(prod, "targetoptions") or prod.targetoptions.get("device"):
        raise ValueError(f"scan_twin_ptx: {kernel_name!r} is not a kernel of {module_name}")
    return _twin.twin_ptx(kernel_name, argtypes, prod, [_twin.dispatcher_unit(sys.modules[module_name])])


# ================================================================================ host side (DM3, W9 refusals)
def _cpu():
    # the CPU W module (host checks, WSource / WSurface); loaded by name, outside the G4.3 scan's import closure
    return importlib.import_module("parcels.gpu._wfield")


def _nlev_device_values(nlev, K):
    """nlev as int32 for the kernels, clipped to [-1, K + 1]: every comparison with k in 0..K is unchanged."""
    return np.ascontiguousarray(np.clip(nlev.astype(np.int64), -1, K + 1).astype(np.int32))


def _grid(n):
    return ((n + BLOCK_SIZE - 1) // BLOCK_SIZE, BLOCK_SIZE)


def live_kernel(disp):
    """The shared kernel-reload-after-close helper (``_context.live_kernel``, D-134 (2)); kept under this name for
    ``_rngdev`` and P4-B2b's callers."""
    from . import _context

    return _context.live_kernel(disp)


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
    live_kernel(_nemo()._w_continuity_kernel)[_grid(ny * nx)](_upload(flux_u), _upload(flux_v), _upload(area),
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
    live_kernel(_nemo()._w_surface_fix_kernel)[_grid(ny * nx)](_upload(w), _upload(d), _upload(H),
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
        kernel = _nemo()._w_seam_continuity_kernel
    else:
        if w_file_up is None or w_cont is not None:
            raise ValueError("source FILE needs w_file_up and no w_cont")
        src = np.asarray(w_file_up)
        # v1.5 W9 (OPEN-77 (a)): a forcing value, float32 (as in the file) or float64; the device widens it exactly once
        # (float32 -> cvt.f64.f32; a float64 value is already wide: the same kernel body, a second signature)
        if src.dtype not in (np.float32, np.float64):
            raise ValueError(f"w_file_up must be float32 or float64, got {src.dtype}")
        if src.shape != (K1 - 1,) + nlev.shape:
            raise ValueError(f"w_file_up must be {(K1 - 1,) + nlev.shape}, got {src.shape}")
        kernel = _nemo()._w_seam_file_kernel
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


# ================================================================================ the W of a loaded record (RT5, RT9)
def check_record_statics(converted, dev):
    """(problem, fixw_problem), each "" if none: whether the uploaded step statics that ``_w_record_kernel`` reads
    reproduce, bit for bit, the converted-mesh arrays of the CPU W (face_fluxes, w_from_continuity, w_at_seam with
    interface_depth / column_depth): nlev_raster == nlev (in 0..K), e2u_f / e1v_f / area_f == e2u / e1v / area,
    zw, the rebuilt face thicknesses == e3u / e3v, e3b_f == e3b at wet columns; and, for FIXW, the CPU surface fix's
    refusals (d[0] == 0.0 and H > 0 at wet columns). Host only, once per step mesh (cached on ``dev``)."""
    cached = getattr(dev, "_w_record_check", None)
    if cached is not None:
        return cached
    h, K, ny, nx = dev.host, dev.K, dev.ny, dev.nx

    def same(a, b):
        a, b = np.ascontiguousarray(a), np.ascontiguousarray(b)
        return a.shape == b.shape and a.dtype == b.dtype and a.tobytes() == b.tobytes()

    bad = []
    nlev = np.asarray(converted.nlev)
    if nlev.shape != (ny, nx) or not np.issubdtype(nlev.dtype, np.integer):
        bad.append(f"nlev {nlev.dtype} {nlev.shape}")
        nlev = h["nlev_raster"].reshape(ny, nx)
    elif not np.array_equal(h["nlev_raster"].reshape(ny, nx), nlev):
        bad.append("nlev_raster != ConvertedMesh.nlev")
    elif nlev.size and (int(nlev.min()) < 0 or int(nlev.max()) > K):
        bad.append("nlev outside 0..K")
    zw = h["zw"]
    if not same(np.asarray(converted.zw).astype(np.float64), zw):
        bad.append("zw")
    for name, key in (("e2u", "e2u_f"), ("e1v", "e1v_f"), ("area", "area_f")):
        a = np.asarray(getattr(converted, name))
        if a.shape != (ny, nx) or not same(a.astype(np.float64).reshape(-1), h[key]):
            bad.append(name)
    ref = np.diff(zw)
    for name, kb_key, th_key in (("e3u", "kbu_f", "e3u_f"), ("e3v", "kbv_f", "e3v_f")):
        full = np.asarray(getattr(converted, name))
        if full.shape != (K, ny, nx):
            bad.append(f"{name} shape {full.shape}")
            continue
        rebuilt = np.repeat(ref[:, None], ny * nx, axis=1)
        kb = h[kb_key]
        c = np.flatnonzero(kb >= 0)
        rebuilt[kb[c].astype(np.int64), c] = h[th_key][c]
        if not same(rebuilt, full.astype(np.float64).reshape(K, ny * nx)):
            bad.append(f"{name} (reference layer + partial level)")
    wet = nlev.reshape(-1) > 0
    e3b = np.asarray(converted.e3b).astype(np.float64).reshape(-1)
    if e3b.shape != (ny * nx,) or not same(h["e3b_f"][wet], e3b[wet]):
        bad.append("e3b at wet columns")
    fix = ""
    if wet.any():
        nl = nlev.reshape(-1)[wet].astype(np.int64)
        H = zw[nl - 1] + e3b[wet]
        if zw[0] != 0.0:
            fix = "d[0] != 0.0 at the wet columns (zw[0] != 0)"
        elif not (H > 0.0).all():
            fix = "H must be > 0 at wet columns"
    out = ("; ".join(bad), fix)
    dev._w_record_check = out
    return out


def launch_record_w(dev, slot, w_staging, from_file, fixw, stream):
    """Issue ``_w_record_kernel`` on ``stream``: the W of the record in ``slot`` (u, v, or the FILE staging array)
    into ``slot.w``. No allocation: the statics are viewed as (ny, nx) (no copy) and the slot's u stands for the
    unread w_up of CONTINUITY."""
    a, ny, nx = dev.arrays, dev.ny, dev.nx

    def s2(name):
        return a[name].reshape(ny, nx)

    w_up = w_staging if from_file else slot.u
    blocks = (ny * nx + BLOCK_SIZE - 1) // BLOCK_SIZE
    live_kernel(_nemo()._w_record_kernel)[blocks, BLOCK_SIZE, stream](
        slot.u, slot.v, w_up, s2("e2u_f"), s2("e1v_f"), s2("area_f"), a["zw"], s2("e3b_f"), s2("kbu_f"), s2("e3u_f"),
        s2("kbv_f"), s2("e3v_f"), s2("nlev_raster"), 1 if from_file else 0, 1 if fixw else 0, slot.w)
