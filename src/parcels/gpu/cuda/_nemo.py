# The device functions below are a port (operand for operand, MERGE_SPEC v1.48 FK3, FK6; v1.5 W2-W11, v1.17 M5, M6) of the
# fork's CPU step (src/parcels/gpu/step/_cpu.py, _cgrid.py, _search.py) and CPU W field (src/parcels/gpu/_wfield.py),
# which are themselves copies of KELP (CliDyn/kelp) files kelp/numerics/nemo_cgrid.py, kelp/numerics/integrators.py,
# kelp/core/mesh.py, kelp/core/geometry.py and kelp/readers/nemo/_vertical.py (lines 74-151, ``nemo_cgrid_w_from_continuity``),
# as installed in the oracle environment: kelp-tracker 1.1.0, git commit e72e3b76f5463d13eb1ee9081c89236b6356ac91.
# KELP's licence follows.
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
"""The NEMO C-grid device module (MERGE_SPEC v1.75 GB5, v1.48 FK1-FK11, v1.47 DM3; D-180 C (a)).

The grid device functions moved here from ``_kernels`` (element search, the C-grid stage interpolation with the in-kernel
time blend of a face value ``_face``, the vertical level lookup) and from ``_wdev`` (the W column functions and kernels),
text unchanged (same ``_rn`` helper calls, same ``_mathfn`` calls, same operation order). The RK4 stage loop, the status
logic and the SoA gather / scatter stay in ``_kernels`` (the step skeleton), which is built over this module by its
``step_kernel(nemo)`` factory.

Every float64 multiply, add, subtract, divide and square root goes through ``_rn`` (FK10); every transcendental
through ``_mathfn`` (FK8, referenced as ``M.<f>`` so that the scan twin can swap the module, FK11 (1)). Each line keeps
the CPU expression as a comment where the port is not obvious. Device functions call each other by bare global name
(one module), so the scan twin can rebuild the whole call tree with the twin's transcendental module.

Searches (FK6): ``_nearest_node`` (KELP's exact grid-hash nearest node, ``_grid_hash_nearest_exact``) and
``_containing_element`` (``_find_containing_element_local``) are separate device functions, reused by the step kernel
and ``_find_elements_kernel`` (and later the Phase 6 sampler, v1.31 TR4).

PW5 per-cell tables (MERGE_SPEC v1.76 PW5, P5-B3a): the cell-only expressions of the search are evaluated once per cell
at build_step_mesh by ``_pw5_node_kernel`` / ``_pw5_elem_kernel``, which call the very lines the search used to evaluate
in the step (moved unchanged into the device functions ``_node_sc`` and ``_elem_geom`` / ``_polygon_frame`` /
``_tri_terms``), and are read in the step instead: ``node_sc`` (sin, cos of each node's latitude, ``_cap_extents``),
``elem_geom`` (each element's bounding box, local frame and barycentric triangle terms) and ``elem_n`` (its vertex
count). No per-particle quantity is tabulated (OPEN-93, MM6). The tables are arguments after the search statics
(``table_types()``); ``_pw5_check_kernel`` recomputes them for the bitwise check (``_probes.pw5_table_mismatches``).

The seam W (v1.5 W1-W11): one thread per (j, i) column (M5); the column device functions hold the whole arithmetic of a
column, every float64 operation through the ``_rn`` helpers (FK10), in the CPU's order (``parcels.gpu._wfield``):

- ``w_continuity_column``: div = (flux_u + flux_v) - flux_u[i-1] - flux_v[j-1]; div *= (k < nlev); the reverse
  sequential sum c[K-1] = div[K-1], c[k] = c[k+1] + div[k]; then ONE division c[k] / area per point; w[K] = 0.
- ``w_file_column``: w = -float64(w_up) with NaN -> 0.0 before the negation (so -0.0), w[K] = 0, 0.0 at k >= nlev.
- ``w_mask_column``: w = 0.0 at k >= nlev, else w_cont (the CONTINUITY branch of ``w_at_seam``).
- ``surface_fix_column`` / ``surface_fix_column_inplace``: correction[k] = ((H - d[k]) / H) * w[0] at k <= nlev of
  a wet column, else 0.0; w_fixed = w - correction at wet columns, 0.0 on land.

The run path (``load_record``, P4-B2c / P4-B2c2) launches ``_w_record_kernel`` (DM3 last sentence), which calls the
same column code without allocating anything: ``w_continuity_record_column`` (face fluxes formed where read from the
slot's float32 u, v and the step statics, then ``_continuity_level``, shared with ``w_continuity_column``) +
``w_mask_column``, or ``w_file_column``; then for FIXW ``surface_fix_record_column_inplace`` (``_fix_point``, shared
with ``surface_fix_column_inplace``; d, H formed from zw, e3b, nlev where read). ``nlev`` is int32 on the device (the host
clips it to [-1, K+1] first, which keeps every comparison k < nlev / k >= nlev / k <= nlev / nlev > 0 of k in 0..K).
The host side of the W (``w_from_continuity``, ``surface_fix``, ``w_at_seam``, the record statics check and launch) stays
in ``_wdev``, which imports the kernels from here.

Importing this module compiles nothing and creates no CUDA context (v1.53 CX2).
"""
from __future__ import annotations

import importlib

from numba import cuda
from numba import float64 as M_F64

from . import _mathfn as M
from . import _rn

add, sub, mul, div, sqrt, floor = _rn.add, _rn.sub, _rn.mul, _rn.div, _rn.sqrt, _rn.floor

# The CPU step modules (Numba CPU, not device code) are loaded by name: they are the source of the constants below,
# not helpers of this module's device code, so they are outside the G4.3 source scan's import closure (the scan reads
# `from X import name` as a possible submodule X.name, which a plain module X cannot answer).
_CPU = importlib.import_module("parcels.gpu.step._cpu")
_CG = importlib.import_module("parcels.gpu.step._cgrid")
_S = importlib.import_module("parcels.gpu.step._search")

# constants: the CPU modules' values (same bits, FK3), never re-typed
DEG2RAD = _S.DEG2RAD
RAD2DEG = _S.RAD2DEG
R_EARTH = _S.R_EARTH_STANDARD
MPD = _CG.METERS_PER_DEG_LAT
AREA_TOL = _S._AREA_TOL
BARY_EPS = _S._BARY_EPS
SHORT_ROW_CELLS = float(_S._GH_EXACT_SHORT_ROW_CELLS)
A1, A2, A3 = _CPU._A[1], _CPU._A[2], _CPU._A[3]
B0, B1, B2, B3 = _CPU._B
INF = 1.0e30


# ================================================================================ NumPy semantics (FK7)
@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _pymod(x, y):
    """NumPy / Python float x % y (npy_divmod): fmod, then the sign fix-up."""
    m = M.fmod(x, y)
    if m != 0.0:
        if (y < 0.0) != (m < 0.0):
            m = add(m, y)
    else:
        m = -0.0 if y < 0.0 else 0.0
    return m


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _wrap_lon(x):
    # ((x + 180.0) % 360.0) - 180.0
    return sub(_pymod(add(x, 180.0), 360.0), 180.0)


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _clamp_lat(x):
    # np.clip(x, -90.0, 90.0); a NaN passes through
    if x < -90.0:
        return -90.0
    if x > 90.0:
        return 90.0
    return x


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _np_maximum(x, y):
    # np.maximum as NumPy computes it (SIMD maxpd plus the NaN fix-up): x if x > y or x is NaN, else y. For equal
    # operands (+0.0 / -0.0) NumPy returns y; FK7's text "x if x >= y" would return x (probe fk7_maximum(+-0.0)).
    if x > y or x != x:
        return x
    return y


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _py_max2(acc, v):
    # one step of Python / Numba builtin max(): select(v > acc, v, acc)
    if v > acc:
        return v
    return acc


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _py_min2(acc, v):
    # one step of builtin min(): select(v < acc, v, acc)
    if v < acc:
        return v
    return acc


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _searchsorted_right(zw, z):
    # np.searchsorted(zw, z, side="right"): count of zw entries <= z (zw ascending)
    n = 0
    for t in range(zw.shape[0]):
        if zw[t] <= z:
            n += 1
    return n


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _d2(xn, yn, zn, xp, yp, zp):
    # (xn - xp) ** 2 + (yn - yp) ** 2 + (zn - zp) ** 2
    a = sub(xn, xp)
    b = sub(yn, yp)
    c = sub(zn, zp)
    return add(add(mul(a, a), mul(b, b)), mul(c, c))


# ================================================================================ nearest node (_search.py)
@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _gh_fold_dlon(lon_p, cell_size, lon_min, nx, wrap_lon):
    dlon = _pymod(sub(lon_p, lon_min), 360.0)
    if not wrap_lon:
        grid_span = mul(float(nx), cell_size)
        if dlon > grid_span and sub(dlon, grid_span) > sub(360.0, dlon):
            dlon = sub(dlon, 360.0)
    return dlon


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _gh_cell_of(lon_p, lat_p, cell_size, lon_min, lat_min, nx, ny, wrap_lon):
    dlon = _gh_fold_dlon(lon_p, cell_size, lon_min, nx, wrap_lon)
    ci = int(div(dlon, cell_size))
    cj = int(div(sub(lat_p, lat_min), cell_size))
    if ci < 0:
        ci = 0
    if ci >= nx:
        ci = nx - 1
    if cj < 0:
        cj = 0
    if cj >= ny:
        cj = ny - 1
    return ci, cj


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _unit_xyz(lon_p, lat_p):
    lat_r = mul(lat_p, DEG2RAD)
    lon_r = mul(lon_p, DEG2RAD)
    cos_lat_p = M.cos(lat_r)
    xp = mul(cos_lat_p, M.cos(lon_r))
    yp = mul(cos_lat_p, M.sin(lon_r))
    zp = M.sin(lat_r)
    return cos_lat_p, xp, yp, zp


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _gh_scan_row_range(cj2, c_lo, c_hi, nx, gh_offsets, gh_node_ids, node_xyz, xp, yp, zp, best, best_d2):
    start = gh_offsets[cj2 * nx + c_lo]
    end = gh_offsets[cj2 * nx + c_hi + 1]
    for k in range(start, end):
        n = gh_node_ids[k]
        d2 = _d2(node_xyz[n, 0], node_xyz[n, 1], node_xyz[n, 2], xp, yp, zp)
        if d2 < best_d2:
            best_d2 = d2
            best = n
    return best, best_d2


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _gh_scan_cell(cell, gh_offsets, gh_node_ids, node_xyz, xp, yp, zp, best, best_d2):
    start = gh_offsets[cell]
    end = gh_offsets[cell + 1]
    for k in range(start, end):
        n = gh_node_ids[k]
        d2 = _d2(node_xyz[n, 0], node_xyz[n, 1], node_xyz[n, 2], xp, yp, zp)
        if d2 < best_d2:
            best_d2 = d2
            best = n
    return best, best_d2


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _gh_scan_row_window(cj2, ci, rx, nx, wrap_lon, gh_offsets, gh_node_ids, node_xyz, xp, yp, zp, best, best_d2):
    if wrap_lon and 2 * rx + 1 >= nx:
        return _gh_scan_row_range(cj2, 0, nx - 1, nx, gh_offsets, gh_node_ids, node_xyz, xp, yp, zp, best, best_d2)
    c_lo = ci - rx
    c_hi = ci + rx
    if wrap_lon:
        if c_lo < 0:
            best, best_d2 = _gh_scan_row_range(cj2, c_lo + nx, nx - 1, nx, gh_offsets, gh_node_ids, node_xyz,
                                               xp, yp, zp, best, best_d2)
            c_lo = 0
        elif c_hi > nx - 1:
            best, best_d2 = _gh_scan_row_range(cj2, 0, c_hi - nx, nx, gh_offsets, gh_node_ids, node_xyz,
                                               xp, yp, zp, best, best_d2)
            c_hi = nx - 1
    else:
        if c_lo < 0:
            c_lo = 0
        if c_hi > nx - 1:
            c_hi = nx - 1
    return _gh_scan_row_range(cj2, c_lo, c_hi, nx, gh_offsets, gh_node_ids, node_xyz, xp, yp, zp, best, best_d2)


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _nearest_3x3(lon_p, lat_p, gh_offsets, gh_node_ids, cell_size, lon_min, lat_min, nx, ny, wrap_lon, node_xyz):
    ci, cj = _gh_cell_of(lon_p, lat_p, cell_size, lon_min, lat_min, nx, ny, wrap_lon)
    cos_lat_p, xp, yp, zp = _unit_xyz(lon_p, lat_p)
    best = -1
    best_d2 = 1e30
    for dj in range(-1, 2):
        cj2 = cj + dj
        if cj2 < 0 or cj2 >= ny:
            continue
        for di in range(-1, 2):
            ci2 = ci + di
            if ci2 < 0:
                ci2 = ci2 + nx if wrap_lon else -1
            elif ci2 >= nx:
                ci2 = ci2 - nx if wrap_lon else -1
            if ci2 < 0:
                continue
            best, best_d2 = _gh_scan_cell(cj2 * nx + ci2, gh_offsets, gh_node_ids, node_xyz, xp, yp, zp,
                                          best, best_d2)
    return best


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _node_sc(lat_n):
    """PW5 table ``node_sc`` (cell-only part of ``_cap_extents``): (np.sin(lat_nr), np.cos(lat_nr)) of a node's
    latitude, lat_nr = lat_n * DEG2RAD. Evaluated once per node by ``_pw5_node_kernel`` (and ``_pw5_check_kernel``)."""
    lat_nr = mul(lat_n, DEG2RAD)
    return M.sin(lat_nr), M.cos(lat_nr)


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _cap_extents(lon_p, lat_p, lon_n, sin_n, cos_n):
    # sin_n, cos_n = _node_sc(lat_n), read from the PW5 table node_sc
    lat_pr = mul(lat_p, DEG2RAD)
    # np.sin(lat_pr) * np.sin(lat_nr) + np.cos(lat_pr) * np.cos(lat_nr) * np.cos((lon_p - lon_n) * DEG2RAD)
    cosd = add(mul(M.sin(lat_pr), sin_n),
               mul(mul(M.cos(lat_pr), cos_n), M.cos(mul(sub(lon_p, lon_n), DEG2RAD))))
    if cosd > 1.0:
        cosd = 1.0
    if cosd < -1.0:
        cosd = -1.0
    theta = M.acos(cosd)
    if theta <= 0.0:
        return 0.0, 0.0
    theta_deg = mul(theta, RAD2DEG)
    if add(abs(lat_p), theta_deg) >= 90.0:
        return theta_deg, 1.0e30
    r = div(M.sin(theta), M.cos(lat_pr))
    if r >= 1.0:
        return theta_deg, 1.0e30
    return theta_deg, mul(M.asin(r), RAD2DEG)


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _anchor_provable_rect(lon_p, lat_p, node, rx, ry, cell_size, lon_min, lat_min, nx, ny, wrap_lon,
                          nodes_lon, node_sc):
    theta_deg, ext_lon = _cap_extents(lon_p, lat_p, nodes_lon[node], node_sc[node, 0], node_sc[node, 1])
    if theta_deg <= 0.0:
        return 0
    dlon = _gh_fold_dlon(lon_p, cell_size, lon_min, nx, wrap_lon)
    lon_q = add(lon_min, dlon)
    ci_raw = int(floor(div(dlon, cell_size)))
    cj_raw = int(floor(div(sub(lat_p, lat_min), cell_size)))
    cj = cj_raw
    if cj < 0:
        cj = 0
    if cj > ny - 1:
        cj = ny - 1
    # lat_p - (lat_min + (cj - ry) * cell_size)
    cov_dn = sub(lat_p, add(lat_min, mul(float(cj - ry), cell_size))) if cj - ry >= 0 else INF
    # (lat_min + (cj + ry + 1) * cell_size) - lat_p
    cov_up = sub(add(lat_min, mul(float(cj + ry + 1), cell_size)), lat_p) if cj + ry <= ny - 1 else INF
    code = 0
    if theta_deg > cov_dn or theta_deg > cov_up:
        code |= 1
    if wrap_lon:
        if 2 * rx + 1 >= nx:
            return code
        if ext_lon >= INF:
            return code | 4
        w_last = sub(360.0, mul(float(nx - 1), cell_size))
        ci = ci_raw % nx
        left = add(lon_min, mul(float(ci - rx), cell_size))
        if ci - rx < 0:
            left = add(left, sub(cell_size, w_last))
        right = add(lon_min, mul(float(ci + rx + 1), cell_size))
        if ci + rx >= nx - 1:
            right = sub(right, sub(cell_size, w_last))
        if ext_lon > sub(lon_q, left) or ext_lon > sub(right, lon_q):
            code |= 2
        return code
    ci = ci_raw
    if ci < 0:
        ci = 0
    if ci > nx - 1:
        ci = nx - 1
    cov_l = sub(lon_q, add(lon_min, mul(float(ci - rx), cell_size))) if ci - rx >= 0 else INF
    cov_r = sub(add(lon_min, mul(float(ci + rx + 1), cell_size)), lon_q) if ci + rx <= nx - 1 else INF
    if cov_l >= INF and cov_r >= INF:
        return code
    if ext_lon >= INF:
        return code | 4
    if ext_lon > cov_l or ext_lon > cov_r:
        code |= 2
    n_lo = add(lon_min, cell_size)
    n_hi = add(lon_min, mul(float(nx - 1), cell_size))
    for t in range(2):
        shift = -360.0 if t == 0 else 360.0
        a = add(sub(lon_q, ext_lon), shift)
        b = add(add(lon_q, ext_lon), shift)
        if b >= n_lo and a <= n_hi:
            return code | 4
    return code


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _nearest_widened(lon_p, lat_p, gh_offsets, gh_node_ids, cell_size, lon_min, lat_min, nx, ny, wrap_lon,
                     node_xyz):
    best = _nearest_3x3(lon_p, lat_p, gh_offsets, gh_node_ids, cell_size, lon_min, lat_min, nx, ny, wrap_lon,
                        node_xyz)
    if best >= 0:
        return best
    ci, cj = _gh_cell_of(lon_p, lat_p, cell_size, lon_min, lat_min, nx, ny, wrap_lon)
    cos_lat_p, xp, yp, zp = _unit_xyz(lon_p, lat_p)
    best_d2 = 1e30
    max_ring = nx if nx > ny else ny
    found_ring = -1
    r = 2
    while r <= max_ring:
        for dj in range(-r, r + 1):
            cj2 = cj + dj
            if cj2 < 0 or cj2 >= ny:
                continue
            if dj == -r or dj == r:
                di_step = 1
            else:
                di_step = 2 * r
            di = -r
            while di <= r:
                ci2 = ci + di
                if wrap_lon:
                    ci2 = ci2 % nx
                elif ci2 < 0 or ci2 >= nx:
                    di += di_step
                    continue
                best, best_d2 = _gh_scan_cell(cj2 * nx + ci2, gh_offsets, gh_node_ids, node_xyz, xp, yp, zp,
                                              best, best_d2)
                di += di_step
        if best >= 0:
            if found_ring < 0:
                found_ring = r
            elif r > found_ring:
                break
        r += 1
    return best


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _nearest_node(lon_p, lat_p, gh_offsets, gh_node_ids, cell_size, lon_min, lat_min, nx, ny, wrap_lon,
                  nodes_lon, node_sc, node_xyz, far_rows):
    """_search._grid_hash_nearest_exact (the batch path's exact mode, ``mesh.exact_nearest`` True); the nodes'
    latitude sin / cos are read from the PW5 table ``node_sc`` (``_node_sc``)."""
    far = mul(float(far_rows), cell_size)
    # lat_p < lat_min - far or lat_p > lat_min + ny * cell_size + far
    if lat_p < sub(lat_min, far) or lat_p > add(add(lat_min, mul(float(ny), cell_size)), far):
        return _nearest_widened(lon_p, lat_p, gh_offsets, gh_node_ids, cell_size, lon_min, lat_min, nx, ny,
                                wrap_lon, node_xyz)
    best = _nearest_3x3(lon_p, lat_p, gh_offsets, gh_node_ids, cell_size, lon_min, lat_min, nx, ny, wrap_lon,
                        node_xyz)
    code = 0
    if best >= 0:
        code = _anchor_provable_rect(lon_p, lat_p, best, 1, 1, cell_size, lon_min, lat_min, nx, ny, wrap_lon,
                                     nodes_lon, node_sc)
        if code == 0:
            return best
        theta_deg, _ext = _cap_extents(lon_p, lat_p, nodes_lon[best], node_sc[best, 0], node_sc[best, 1])
        if theta_deg > far:
            return best
    ci, cj = _gh_cell_of(lon_p, lat_p, cell_size, lon_min, lat_min, nx, ny, wrap_lon)
    cos_lat_p, xp, yp, zp = _unit_xyz(lon_p, lat_p)
    best_d2 = 1.0e30
    if best >= 0:
        best_d2 = _d2(node_xyz[best, 0], node_xyz[best, 1], node_xyz[best, 2], xp, yp, zp)
    rx = 1
    ry = 1
    # 360.0 * cos_lat_p <= _GH_EXACT_SHORT_ROW_CELLS * cell_size
    short_row = mul(360.0, cos_lat_p) <= mul(SHORT_ROW_CELLS, cell_size)
    if wrap_lon:
        rx_max = nx // 2
        if rx_max < 1:
            rx_max = 1
    else:
        rx_max = ci if ci > nx - 1 - ci else nx - 1 - ci
    ry_max = cj if cj > ny - 1 - cj else ny - 1 - cj
    abs_lat = lat_p if lat_p >= 0.0 else -lat_p
    dlon_q = _gh_fold_dlon(lon_p, cell_size, lon_min, nx, wrap_lon)
    while True:
        if best >= 0 and code == 0:
            code = _anchor_provable_rect(lon_p, lat_p, best, rx, ry, cell_size, lon_min, lat_min, nx, ny,
                                         wrap_lon, nodes_lon, node_sc)
            if code == 0:
                return best
        # 2.0 * np.arcsin(0.5 * np.sqrt(best_d2)) * RAD2DEG > far
        if best < 0 or mul(mul(2.0, M.asin(mul(0.5, sqrt(best_d2)))), RAD2DEG) > far:
            if wrap_lon:
                cols_full = 2 * rx + 1 >= nx
            else:
                cols_full = ci - rx <= 0 and ci + rx >= nx - 1
            clear = INF if ry >= ry_max else mul(float(ry), cell_size)
            if not cols_full:
                lat_edge = add(abs_lat, mul(float(ry + 1), cell_size))
                if lat_edge >= 90.0:
                    clear_lon = 0.0
                else:
                    dl = mul(float(rx), cell_size)
                    if not wrap_lon:
                        # x = dlon_q if dlon_q > 0.0 else 0.0. With a literal 0.0 NVVM folds this select into
                        # PTX max.f64 (same value, but FK9 forbids the instruction); zero is +0.0 computed from the
                        # finite, positive grid-hash cell size (x + (-x) == +0.0 in round-to-nearest), which NVVM
                        # cannot prove non-NaN, so the compare and select stay as written.
                        zero = sub(cell_size, cell_size)
                        x = dlon_q if dlon_q > zero else zero
                        w = mul(float(nx), cell_size)
                        if x > w:
                            x = w
                        near_edge = x if x < sub(w, x) else sub(w, x)
                        dl_cut = add(sub(360.0, w), near_edge)
                        if dl_cut < dl:
                            dl = dl_cut
                    if dl > 180.0:
                        dl = 180.0
                    # np.arcsin(np.sin(dl * DEG2RAD) * np.cos(lat_edge * DEG2RAD)) * RAD2DEG
                    clear_lon = mul(M.asin(mul(M.sin(mul(dl, DEG2RAD)), M.cos(mul(lat_edge, DEG2RAD)))), RAD2DEG)
                if clear_lon < clear:
                    clear = clear_lon
            if clear >= far:
                if best >= 0:
                    return best
                return _nearest_widened(lon_p, lat_p, gh_offsets, gh_node_ids, cell_size, lon_min, lat_min, nx,
                                        ny, wrap_lon, node_xyz)
        if best >= 0:
            grow_x = (code & 2) != 0
            grow_y = (code & 1) != 0
            all_x = (code & 4) != 0
            code = 0
        elif short_row:
            grow_x = False
            grow_y = True
            all_x = True
        else:
            grow_x = True
            grow_y = True
            all_x = False
        if rx >= rx_max:
            grow_x = False
            all_x = False
        if ry >= ry_max:
            grow_y = False
        if not (grow_x or grow_y or all_x):
            if best >= 0:
                return best
            return _nearest_widened(lon_p, lat_p, gh_offsets, gh_node_ids, cell_size, lon_min, lat_min, nx, ny,
                                    wrap_lon, node_xyz)
        rx_new = rx_max if all_x else (rx + 1 if grow_x else rx)
        ry_new = ry + 1 if grow_y else ry
        j_lo = cj - ry if cj - ry > 0 else 0
        j_hi = cj + ry if cj + ry < ny - 1 else ny - 1
        if rx_new > rx:
            if wrap_lon and 2 * rx_new + 1 >= nx and rx_new - rx > 1:
                for cj2 in range(j_lo, j_hi + 1):
                    c_lo = (ci + rx + 1) % nx
                    c_hi = (ci - rx - 1) % nx
                    if c_lo <= c_hi:
                        best, best_d2 = _gh_scan_row_range(cj2, c_lo, c_hi, nx, gh_offsets, gh_node_ids, node_xyz,
                                                           xp, yp, zp, best, best_d2)
                    else:
                        best, best_d2 = _gh_scan_row_range(cj2, c_lo, nx - 1, nx, gh_offsets, gh_node_ids,
                                                           node_xyz, xp, yp, zp, best, best_d2)
                        best, best_d2 = _gh_scan_row_range(cj2, 0, c_hi, nx, gh_offsets, gh_node_ids, node_xyz,
                                                           xp, yp, zp, best, best_d2)
            elif not wrap_lon and rx_new - rx > 1:
                for cj2 in range(j_lo, j_hi + 1):
                    if ci - rx - 1 >= 0:
                        c_lo = ci - rx_new if ci - rx_new > 0 else 0
                        best, best_d2 = _gh_scan_row_range(cj2, c_lo, ci - rx - 1, nx, gh_offsets, gh_node_ids,
                                                           node_xyz, xp, yp, zp, best, best_d2)
                    if ci + rx + 1 <= nx - 1:
                        c_hi = ci + rx_new if ci + rx_new < nx - 1 else nx - 1
                        best, best_d2 = _gh_scan_row_range(cj2, ci + rx + 1, c_hi, nx, gh_offsets, gh_node_ids,
                                                           node_xyz, xp, yp, zp, best, best_d2)
            else:
                for r in range(rx + 1, rx_new + 1):
                    if wrap_lon:
                        c_left = (ci - r) % nx
                        two = 2 * r + 1 <= nx
                        c_right = (ci + r) % nx
                        for cj2 in range(j_lo, j_hi + 1):
                            best, best_d2 = _gh_scan_cell(cj2 * nx + c_left, gh_offsets, gh_node_ids, node_xyz,
                                                          xp, yp, zp, best, best_d2)
                            if two:
                                best, best_d2 = _gh_scan_cell(cj2 * nx + c_right, gh_offsets, gh_node_ids,
                                                              node_xyz, xp, yp, zp, best, best_d2)
                    else:
                        for side in range(2):
                            c2 = ci - r if side == 0 else ci + r
                            if c2 < 0 or c2 > nx - 1:
                                continue
                            for cj2 in range(j_lo, j_hi + 1):
                                best, best_d2 = _gh_scan_cell(cj2 * nx + c2, gh_offsets, gh_node_ids, node_xyz,
                                                              xp, yp, zp, best, best_d2)
        for r in range(ry + 1, ry_new + 1):
            for side in range(2):
                cj2 = cj - r if side == 0 else cj + r
                if cj2 < 0 or cj2 > ny - 1:
                    continue
                best, best_d2 = _gh_scan_row_window(cj2, ci, rx_new, nx, wrap_lon, gh_offsets, gh_node_ids,
                                                    node_xyz, xp, yp, zp, best, best_d2)
        rx = rx_new
        ry = ry_new


# ================================================================================ containing element (_search.py)
# PW5 (MERGE_SPEC v1.76; P5-B3a): the cell-only part of the element test (the vertex gather, the bounding box of
# _element_contains, the local frame of _polygon_contains and the per-triangle terms of _bary_inside) is evaluated once
# per element by ``_elem_geom`` (lines moved unchanged from those functions: same ``_rn`` / ``_mathfn`` calls, same
# operation order) into the table ``elem_geom`` (one row of ELEM_GEOM_WIDTH float64 per element, columns G_*) and
# ``elem_n`` (the vertex count n, int32); the per-particle part reads the row. Row layout:
G_LON_REF, G_DMIN, G_DMAX, G_LMIN, G_LMAX = 0, 1, 2, 3, 4      # _element_contains: lon_n[0], dlon and lat bounds
G_LON0, G_LAT0, G_COS_LAT0 = 5, 6, 7                            # _polygon_contains: the local frame
G_TRI = 8                                                       # triangle t's terms at G_TRI + TRI_W * t
T_CX, T_CY, T_BY_CY, T_CX_BX, T_CY_AY, T_AX_CX, T_DENOM = 0, 1, 2, 3, 4, 5, 6
TRI_W = 7                                                       # cx, cy, by-cy, cx-bx, cy-ay, ax-cx, denom
N_TRI = 2                                                       # triangles (0, 1, 2), (0, 2, 3) of a quad
ELEM_GEOM_WIDTH = G_TRI + TRI_W * N_TRI                         # 22


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _tri_terms(ax, ay, bx, by, cx, cy, geom, c, o):
    """The cell-only terms of _bary_inside for the triangle (a, b, c) into geom[c, o:o + TRI_W] (PW5)."""
    s_bc = sub(by, cy)
    s_cb = sub(cx, bx)
    s_ac = sub(ax, cx)
    # (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
    denom = add(mul(s_bc, s_ac), mul(s_cb, sub(ay, cy)))
    geom[c, o + T_CX] = cx
    geom[c, o + T_CY] = cy
    geom[c, o + T_BY_CY] = s_bc
    geom[c, o + T_CX_BX] = s_cb
    geom[c, o + T_CY_AY] = sub(cy, ay)
    geom[c, o + T_AX_CX] = s_ac
    geom[c, o + T_DENOM] = denom


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _bary_inside(px, py, geom, c, o):
    """_barycentric_weights_tri, then np.all(w >= _BARY_EPS); the triangle's cell-only terms (``_tri_terms``) are read
    from geom[c, o:o + TRI_W]."""
    cx = geom[c, o + T_CX]
    cy = geom[c, o + T_CY]
    denom = geom[c, o + T_DENOM]
    if abs(denom) < AREA_TOL:
        return -1.0 >= BARY_EPS
    dpx = sub(px, cx)
    dpy = sub(py, cy)
    # ((by - cy) * (px - cx) + (cx - bx) * (py - cy)) / denom
    w1 = div(add(mul(geom[c, o + T_BY_CY], dpx), mul(geom[c, o + T_CX_BX], dpy)), denom)
    # ((cy - ay) * (px - cx) + (ax - cx) * (py - cy)) / denom
    w2 = div(add(mul(geom[c, o + T_CY_AY], dpx), mul(geom[c, o + T_AX_CX], dpy)), denom)
    w3 = sub(sub(1.0, w1), w2)
    return w1 >= BARY_EPS and w2 >= BARY_EPS and w3 >= BARY_EPS


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _polygon_contains(geom, c, n, lon_p, lat_p):
    """_polygon_contains_bool with _project_to_local_xy for element c of n (3 or 4) vertices; the frame and the
    triangles' terms (``_polygon_frame``) are read from geom[c]."""
    if n < 3:
        return False
    lon0 = geom[c, G_LON0]
    lat0 = geom[c, G_LAT0]
    cos_lat0 = geom[c, G_COS_LAT0]
    dlon_p = sub(_pymod(add(sub(lon_p, lon0), 180.0), 360.0), 180.0)
    dlat_p = sub(lat_p, lat0)
    px = mul(mul(mul(dlon_p, DEG2RAD), R_EARTH), cos_lat0)
    py = mul(mul(dlat_p, DEG2RAD), R_EARTH)
    if n == 3:
        return _bary_inside(px, py, geom, c, G_TRI)
    for i in range(1, n - 1):
        # triangle (0, i, i + 1)
        if _bary_inside(px, py, geom, c, G_TRI + TRI_W * (i - 1)):
            return True
    return False


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _element_contains(c, lon_p, lat_p, elem_geom, elem_n):
    """The bounding-box test of _find_containing_element_local, then _polygon_contains; the element's cell-only
    quantities are read from the PW5 tables (``_elem_geom``)."""
    n = elem_n[c]
    if n < 3:
        return False
    dlon_p = sub(_pymod(add(sub(lon_p, elem_geom[c, G_LON_REF]), 180.0), 360.0), 180.0)
    if dlon_p > elem_geom[c, G_DMAX] or dlon_p < elem_geom[c, G_DMIN]:
        return False
    if lat_p > elem_geom[c, G_LMAX] or lat_p < elem_geom[c, G_LMIN]:
        return False
    return _polygon_contains(elem_geom, c, n, lon_p, lat_p)


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _polygon_frame(lon_n, lat_n, n, geom, c):
    """PW5 (cell-only part of _polygon_contains, lines unchanged): the local frame (lon0, lat0, cos_lat0) of the first
    n (3 or 4) entries of lon_n, lat_n, the vertices' local x, y, and each triangle's terms (``_tri_terms``) into
    geom[c]."""
    lo = lon_n[0]
    hi = lon_n[0]
    for k in range(n):
        if lon_n[k] < lo:
            lo = lon_n[k]
        if lon_n[k] > hi:
            hi = lon_n[k]
    if sub(hi, lo) > 180.0:
        ref = lon_n[0]
        dsum = 0.0
        for k in range(n):
            # dsum += ((lon_nodes[k] - ref + 180.0) % 360.0) - 180.0
            dsum = add(dsum, sub(_pymod(add(sub(lon_n[k], ref), 180.0), 360.0), 180.0))
        lon0 = add(ref, div(dsum, float(n)))
    else:
        acc = 0.0                                   # np.mean (Numba): sequential sum from 0, then / size
        for k in range(n):
            acc = add(acc, lon_n[k])
        lon0 = div(acc, float(n))
    acc = 0.0
    for k in range(n):
        acc = add(acc, lat_n[k])
    lat0 = div(acc, float(n))
    cos_lat0 = M.cos(mul(lat0, DEG2RAD))
    xs = cuda.local.array(4, dtype=M_F64)
    ys = cuda.local.array(4, dtype=M_F64)
    for k in range(n):
        dlon = sub(_pymod(add(sub(lon_n[k], lon0), 180.0), 360.0), 180.0)
        dlat = sub(lat_n[k], lat0)
        xs[k] = mul(mul(mul(dlon, DEG2RAD), R_EARTH), cos_lat0)   # dlon_n * DEG2RAD * R * cos_lat0
        ys[k] = mul(mul(dlat, DEG2RAD), R_EARTH)
    geom[c, G_LON0] = lon0
    geom[c, G_LAT0] = lat0
    geom[c, G_COS_LAT0] = cos_lat0
    for i in range(1, n - 1):
        # triangle (0, i, i + 1): _polygon_contains's _bary_inside(px, py, xs[0], ys[0], xs[i], ys[i], xs[i + 1], ...)
        _tri_terms(xs[0], ys[0], xs[i], ys[i], xs[i + 1], ys[i + 1], geom, c, G_TRI + TRI_W * (i - 1))


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _elem_geom(c, elem_nodes, nodes_lon, nodes_lat, geom):
    """PW5 tables of element c (cell-only part of _element_contains, lines unchanged): the vertex gather, the bounding
    box, then ``_polygon_frame``, into geom[c] (every entry written: 0.0 where unused); returns the vertex count n (the
    ``elem_n`` entry; n < 3: the element contains no point and the row is all 0.0). Evaluated once per element by
    ``_pw5_elem_kernel`` (and ``_pw5_check_kernel``)."""
    for k in range(geom.shape[1]):
        geom[c, k] = 0.0
    nv = elem_nodes.shape[1]
    lon_n = cuda.local.array(4, dtype=M_F64)
    lat_n = cuda.local.array(4, dtype=M_F64)
    n = 0
    for j in range(nv):
        v = elem_nodes[c, j]
        if v < 0:
            continue
        if j == 3 and nv == 4 and elem_nodes[c, 3] == elem_nodes[c, 0] and elem_nodes[c, 0] >= 0:
            continue
        lon_n[n] = nodes_lon[v]
        lat_n[n] = nodes_lat[v]
        n += 1
    if n < 3:
        return n
    lon_ref = lon_n[0]
    dmax = 0.0
    dmin = 0.0
    lmax = 0.0
    lmin = 0.0
    for k in range(n):
        d = sub(_pymod(add(sub(lon_n[k], lon_ref), 180.0), 360.0), 180.0)
        if k == 0:
            dmax = d
            dmin = d
            lmax = lat_n[0]
            lmin = lat_n[0]
        else:
            if d > dmax:
                dmax = d
            if d < dmin:
                dmin = d
            if lat_n[k] > lmax:
                lmax = lat_n[k]
            if lat_n[k] < lmin:
                lmin = lat_n[k]
    geom[c, G_LON_REF] = lon_ref
    geom[c, G_DMIN] = dmin
    geom[c, G_DMAX] = dmax
    geom[c, G_LMIN] = lmin
    geom[c, G_LMAX] = lmax
    _polygon_frame(lon_n, lat_n, n, geom, c)
    return n


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _containing_element(lon_p, lat_p, nn_node, node_to_elems, node_to_elems_count, elem_nodes, elem_geom, elem_n):
    """_find_containing_element_local: (element, found)."""
    count = int(node_to_elems_count[nn_node])
    if count == 0:
        return -1, False
    for k in range(count):
        c = int(node_to_elems[nn_node, k])
        if c < 0:
            continue
        if _element_contains(c, lon_p, lat_p, elem_geom, elem_n):
            return c, True
    for k in range(count):
        e = int(node_to_elems[nn_node, k])
        if e < 0:
            continue
        for j in range(elem_nodes.shape[1]):
            v = int(elem_nodes[e, j])
            if v < 0 or v == nn_node:
                continue
            count_v = int(node_to_elems_count[v])
            for kk in range(count_v):
                c = int(node_to_elems[v, kk])
                if c < 0:
                    continue
                touches_nn = False
                for jj in range(elem_nodes.shape[1]):
                    if int(elem_nodes[c, jj]) == nn_node:
                        touches_nn = True
                        break
                if touches_nn:
                    continue
                if _element_contains(c, lon_p, lat_p, elem_geom, elem_n):
                    return c, True
    return -1, False


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _find(lon_p, lat_p, gh_offsets, gh_node_ids, cell_size, lon_min, lat_min, gnx, gny, wrap_lon, far_rows,
          nodes_lon, nodes_lat, node_xyz, node_to_elems, node_to_elems_count, elem_nodes, node_sc, elem_geom, elem_n):
    """find_nearest_nodes then find_containing_elements for one point: (nearest node, element or -1, found). The
    arguments are the search statics (``static_types()[0]``; nodes_lat is read through its PW5 table) followed by the
    PW5 tables (``table_types()``)."""
    nn = _nearest_node(lon_p, lat_p, gh_offsets, gh_node_ids, cell_size, lon_min, lat_min, gnx, gny, wrap_lon,
                       nodes_lon, node_sc, node_xyz, far_rows)
    e, ok = _containing_element(lon_p, lat_p, nn, node_to_elems, node_to_elems_count, elem_nodes, elem_geom, elem_n)
    if not ok:
        e = -1
    return nn, e, ok


@cuda.jit(fastmath=False, lto=False, cache=True)
def _find_elements_kernel(lon, lat, out, gh_offsets, gh_node_ids, cell_size, lon_min, lat_min, gnx, gny, wrap_lon,
                          far_rows, nodes_lon, nodes_lat, node_xyz, node_to_elems, node_to_elems_count, elem_nodes,
                          node_sc, elem_geom, elem_n):
    t = cuda.grid(1)
    if t >= lon.shape[0]:
        return
    nn, e, ok = _find(lon[t], lat[t], gh_offsets, gh_node_ids, cell_size, lon_min, lat_min, gnx, gny, wrap_lon,
                      far_rows, nodes_lon, nodes_lat, node_xyz, node_to_elems, node_to_elems_count, elem_nodes,
                      node_sc, elem_geom, elem_n)
    out[t] = e if ok else -1


# ================================================================================ PW5 table kernels (a thread per cell)
@cuda.jit(fastmath=False, lto=False, cache=True)
def _pw5_node_kernel(nodes_lat, node_sc):
    """PW5 table ``node_sc`` (n_nodes, 2): (sin, cos) of each node's latitude, ``_node_sc``; at build_step_mesh."""
    t = cuda.grid(1)
    if t >= nodes_lat.shape[0]:
        return
    s, c = _node_sc(nodes_lat[t])
    node_sc[t, 0] = s
    node_sc[t, 1] = c


@cuda.jit(fastmath=False, lto=False, cache=True)
def _pw5_elem_kernel(elem_nodes, nodes_lon, nodes_lat, elem_geom, elem_n):
    """PW5 tables ``elem_geom`` (n_elem, ELEM_GEOM_WIDTH) and ``elem_n`` (n_elem,): ``_elem_geom`` of each element; at
    build_step_mesh."""
    t = cuda.grid(1)
    if t >= elem_nodes.shape[0]:
        return
    elem_n[t] = _elem_geom(t, elem_nodes, nodes_lon, nodes_lat, elem_geom)


@cuda.jit(fastmath=False, lto=False, cache=True)
def _pw5_check_kernel(nodes_lat, elem_nodes, nodes_lon, node_sc, elem_geom, elem_n):
    """The PW5 bitwise check's recomputation (``parcels.gpu.cuda._probes.pw5_table_mismatches``; not a parity-path
    kernel): thread t evaluates the cell-only expressions inline, ``_node_sc`` of node t and ``_elem_geom`` of element
    t, in a kernel other than the table kernels, into the given output arrays (shapes of the tables)."""
    t = cuda.grid(1)
    if t < nodes_lat.shape[0]:
        s, c = _node_sc(nodes_lat[t])
        node_sc[t, 0] = s
        node_sc[t, 1] = c
    if t < elem_nodes.shape[0]:
        elem_n[t] = _elem_geom(t, elem_nodes, nodes_lon, nodes_lat, elem_geom)


def pw5_table_shapes(n_nodes, n_elem):
    """{table name: (shape, NumPy dtype name)} of the PW5 tables of a mesh of n_nodes nodes and n_elem elements, in the
    order of ``table_types()`` (the byte counts of the plan are ``parcels.gpu.backend._registry.pw5_table_bytes``)."""
    return {"node_sc": ((int(n_nodes), 2), "float64"),
            "elem_geom": ((int(n_elem), ELEM_GEOM_WIDTH), "float64"),
            "elem_n": ((int(n_elem),), "int32")}


# ================================================================================ face values (FK4)
@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _face(q, A, B, N, outer, alpha, beta, smode, salpha, sbeta):
    """Stage value of the face at flat index q, formed where it is read (FK4): the outer blend of the bracket records
    (_blend_record: r = beta*x; r += alpha*y) and the stage blend (_stage_vels: (1.0 - alpha) * a + alpha * b)."""
    if outer == 0:
        vel = float(A[q])
    elif outer == 1:
        vel = float(B[q])
    else:
        vel = add(mul(beta, float(A[q])), mul(alpha, float(B[q])))
    if smode == 0:
        return vel
    xn = float(N[q])
    if smode == 1:
        return xn
    return add(mul(sbeta, vel), mul(salpha, xn))


# ================================================================================ C-grid interpolation (_cgrid.py)
@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _e3face(zw, kb_f, e3_f, f, k):
    if k == kb_f[f]:
        return e3_f[f]
    return sub(zw[k + 1], zw[k])


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _interp(xp, yp, zp, nn_node, elem_hint, time_dir,
            node_to_elems, node_to_elems_count, elem_nodes, nodes_lon, nodes_lat, elem_geom, elem_n, corners, elem_ji,
            nlev_e, nx, e2u_f, e1v_f, area_f, zw, e3b_f, kbu_f, e3u_f, kbv_f, e3v_f,
            uA, uB, uN, vA, vB, vN, wA, wB, wN, outer, alpha, beta, smode, salpha, sbeta):
    """_interp_nemo_cgrid_core (3-D, e2u / e1v present): (U, V, ds/dt, ok)."""
    if elem_hint >= 0:
        e = elem_hint
    else:
        e, in_dom = _containing_element(xp, yp, nn_node, node_to_elems, node_to_elems_count, elem_nodes,
                                        elem_geom, elem_n)
        if not in_dom:
            return 0.0, 0.0, 0.0, False
    if nlev_e[e] <= 0:
        return 0.0, 0.0, 0.0, True
    j = int(elem_ji[e, 0])
    i = int(elem_ji[e, 1])
    nynx = area_f.shape[0]
    if zp >= nlev_e[e]:
        return 0.0, 0.0, 0.0, True
    kz = int(floor(zp))
    if kz < 0:
        kz = 0
    if kz > zw.shape[0] - 2:
        kz = zw.shape[0] - 2
    c = j * nx + i
    e3c = sub(zw[kz + 1], zw[kz])
    if kz == nlev_e[e] - 1:
        e3c = e3b_f[c]
    fW = div(_e3face(zw, kbu_f, e3u_f, c - 1, kz), e3c)
    fE = div(_e3face(zw, kbu_f, e3u_f, c, kz), e3c)
    fS = div(_e3face(zw, kbv_f, e3v_f, c - nx, kz), e3c)
    fN = div(_e3face(zw, kbv_f, e3v_f, c, kz), e3c)
    ko = kz * nynx
    uW = _face(ko + j * nx + i - 1, uA, uB, uN, outer, alpha, beta, smode, salpha, sbeta)
    uE = _face(ko + j * nx + i, uA, uB, uN, outer, alpha, beta, smode, salpha, sbeta)
    vS = _face(ko + (j - 1) * nx + i, vA, vB, vN, outer, alpha, beta, smode, salpha, sbeta)
    vN_ = _face(ko + j * nx + i, vA, vB, vN, outer, alpha, beta, smode, salpha, sbeta)
    cosl = M.cos(mul(yp, DEG2RAD))
    # px[k] = (((nodes_lon[nd] - xp + 180.0) % 360.0) - 180.0) * cosl * M ; py[k] = (nodes_lat[nd] - yp) * M
    nd = int(corners[e, 0])
    px0 = mul(mul(sub(_pymod(add(sub(nodes_lon[nd], xp), 180.0), 360.0), 180.0), cosl), MPD)
    py0 = mul(sub(nodes_lat[nd], yp), MPD)
    nd = int(corners[e, 1])
    px1 = mul(mul(sub(_pymod(add(sub(nodes_lon[nd], xp), 180.0), 360.0), 180.0), cosl), MPD)
    py1 = mul(sub(nodes_lat[nd], yp), MPD)
    nd = int(corners[e, 2])
    px2 = mul(mul(sub(_pymod(add(sub(nodes_lon[nd], xp), 180.0), 360.0), 180.0), cosl), MPD)
    py2 = mul(sub(nodes_lat[nd], yp), MPD)
    nd = int(corners[e, 3])
    px3 = mul(mul(sub(_pymod(add(sub(nodes_lon[nd], xp), 180.0), 360.0), 180.0), cosl), MPD)
    py3 = mul(sub(nodes_lat[nd], yp), MPD)
    a0 = px0
    a1 = sub(px1, px0)
    a2 = sub(px3, px0)
    a3 = sub(add(sub(px0, px1), px2), px3)          # px[0] - px[1] + px[2] - px[3]
    b0 = py0
    b1 = sub(py1, py0)
    b2 = sub(py3, py0)
    b3 = sub(add(sub(py0, py1), py2), py3)
    # scale = max(abs(a1), abs(a2), abs(b1), abs(b2), 1e-30)
    scale = _py_max2(_py_max2(_py_max2(_py_max2(abs(a1), abs(a2)), abs(b1)), abs(b2)), 1e-30)
    aa = sub(mul(a3, b2), mul(a2, b3))
    bb = sub(add(sub(mul(a3, b0), mul(a0, b3)), mul(a1, b2)), mul(a2, b1))   # a3*b0 - a0*b3 + a1*b2 - a2*b1
    cc = sub(mul(a1, b0), mul(a0, b1))
    tol = mul(mul(1e-12, scale), scale)
    eta = 0.0
    if abs(aa) < tol:
        if abs(bb) < 1e-300:
            return 0.0, 0.0, 0.0, False
        eta = div(-cc, bb)
    else:
        disc = sub(mul(bb, bb), mul(mul(4.0, aa), cc))   # bb * bb - 4.0 * aa * cc
        if disc < 0.0:
            disc = 0.0
        sq = sqrt(disc)
        r1 = div(add(-bb, sq), mul(2.0, aa))
        r2 = div(sub(-bb, sq), mul(2.0, aa))
        d1 = _py_max2(_py_max2(0.0, -r1), sub(r1, 1.0))
        d2 = _py_max2(_py_max2(0.0, -r2), sub(r2, 1.0))
        eta = r1 if d1 <= d2 else r2
    eta = _py_min2(_py_max2(eta, 0.0), 1.0)
    den = add(a1, mul(a3, eta))
    den2 = add(b1, mul(b3, eta))
    if abs(den) >= abs(den2):
        xi = div(sub(sub(0.0, a0), mul(a2, eta)), den)
    else:
        xi = div(sub(sub(0.0, b0), mul(b2, eta)), den2)
    xi = _py_min2(_py_max2(xi, 0.0), 1.0)
    U0 = mul(mul(fW, uW), e2u_f[j * nx + i - 1])
    U1 = mul(mul(fE, uE), e2u_f[j * nx + i])
    V0 = mul(mul(fS, vS), e1v_f[(j - 1) * nx + i])
    V1 = mul(mul(fN, vN_), e1v_f[j * nx + i])
    dxdxi = add(mul(sub(1.0, eta), a1), mul(eta, sub(px2, px3)))
    dydxi = add(mul(sub(1.0, eta), b1), mul(eta, sub(py2, py3)))
    dxdeta = add(mul(sub(1.0, xi), a2), mul(xi, sub(px2, px1)))
    dydeta = add(mul(sub(1.0, xi), b2), mul(xi, sub(py2, py1)))
    det = sub(mul(dxdxi, dydeta), mul(dxdeta, dydxi))
    adet = abs(det)
    if adet < tol:
        return 0.0, 0.0, 0.0, False
    dxi = div(add(mul(sub(1.0, xi), U0), mul(xi, U1)), adet)
    deta = div(add(mul(sub(1.0, eta), V0), mul(eta, V1)), adet)
    U = add(mul(dxdxi, dxi), mul(dxdeta, deta))
    V = add(mul(dydxi, dxi), mul(dydeta, deta))
    zeta = _py_min2(_py_max2(sub(zp, float(kz)), 0.0), 1.0)
    wk = _face(ko + j * nx + i, wA, wB, wN, outer, alpha, beta, smode, salpha, sbeta)
    wk1 = _face(ko + nynx + j * nx + i, wA, wB, wN, outer, alpha, beta, smode, salpha, sbeta)
    # ((1.0 - zeta) * w_k + zeta * w_k1) * area / (adet * e3c)
    W = div(mul(add(mul(sub(1.0, zeta), wk), mul(zeta, wk1)), area_f[j * nx + i]), mul(adet, e3c))
    return mul(time_dir, U), mul(time_dir, V), mul(time_dir, W), True


# ================================================================================ level coordinate (_cpu.py)
@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _cell_thickness(e, ok, k, elem_ji, nx, nlev_raster, e3b_f, zw):
    """_cell_thickness: (k clipped to [0, K-1], thickness of level k in element e, start cell 0 if not found)."""
    c = elem_ji[e, 0] * nx + elem_ji[e, 1] if ok else 0
    if k < 0:
        k = 0
    if k > zw.shape[0] - 2:
        k = zw.shape[0] - 2
    if k == nlev_raster[c] - 1:
        return k, e3b_f[c]
    return k, sub(zw[k + 1], zw[k])


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _z_to_s(z, e, ok, elem_ji, nx, nlev_raster, e3b_f, zw):
    # k = searchsorted(zw, z, 'right') - 1 ; k + (z - zw[k]) / e3
    k, e3 = _cell_thickness(e, ok, _searchsorted_right(zw, z) - 1, elem_ji, nx, nlev_raster, e3b_f, zw)
    return add(float(k), div(sub(z, zw[k]), e3))


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _s_to_z(s, e, ok, elem_ji, nx, nlev_raster, e3b_f, zw):
    # k = floor(s).astype(int) ; zw[k] + (s - k) * e3
    k, e3 = _cell_thickness(e, ok, int(floor(s)), elem_ji, nx, nlev_raster, e3b_f, zw)
    return add(zw[k], mul(sub(s, float(k)), e3))


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _z0(lat):
    # np.maximum(np.cos(lat * DEG2RAD) * METERS_PER_DEG_LAT, 1.0)
    return _np_maximum(mul(M.cos(mul(lat, DEG2RAD)), MPD), 1.0)


# ================================================================================ W column device functions
@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _continuity_level(kk, k, c, fu, fv, fu_w, fv_s, j, i, nl):
    """One level of the continuity integral (shared by both continuity columns): the divergence of level k from the
    face fluxes of the column (fu, fv) and of its west / south neighbours (fu_w, fv_s, read only if i >= 1 / j >= 1),
    masked by k < nlev, added to the reverse cumulative sum c (kk = K - 1 - k); returns the new c."""
    dv = add(fu, fv)                                        # div = flux_u + flux_v
    if i >= 1:
        dv = sub(dv, fu_w)                                  # div[:, :, 1:] -= flux_u[:, :, :-1]
    if j >= 1:
        dv = sub(dv, fv_s)                                  # div[:, 1:, :] -= flux_v[:, :-1, :]
    m = 0.0
    if k < nl:
        m = 1.0
    dv = mul(dv, m)                                         # div *= (k < nlev)  (bool -> 1.0 / 0.0)
    if kk == 0:
        return dv                                           # np.cumsum(div[::-1])[0] = div[K-1]
    return add(c, dv)                                       # c[k] = c[k+1] + div[k]


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def w_continuity_column(j, i, flux_u, flux_v, area, nlev, w):
    """KELP's continuity W of column (j, i) into w[:, j, i] (v1.5 W2; _wfield.w_from_continuity)."""
    K = flux_u.shape[0]
    nl = nlev[j, i]
    a = area[j, i]
    c = 0.0
    for kk in range(K):
        k = K - 1 - kk
        fu_w = 0.0
        fv_s = 0.0
        if i >= 1:
            fu_w = flux_u[k, j, i - 1]
        if j >= 1:
            fv_s = flux_v[k, j - 1, i]
        c = _continuity_level(kk, k, c, flux_u[k, j, i], flux_v[k, j, i], fu_w, fv_s, j, i, nl)
        w[k, j, i] = div(c, a)                              # one division per point
    w[K, j, i] = 0.0


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _face_flux(x, e_h, kb, e3_part, zw, k, j, i):
    """face_fluxes at (k, j, i) from a stored float32 record value (exact widening): (x * e_h) * e3, where e3 is the
    face thickness rebuilt from the step statics, e3 = zw[k+1] - zw[k] (np.diff, the reference layer) except at the
    partial level kb[j, i], where it is e3_part[j, i] (_cpu._partial_level; equality with ConvertedMesh.e3u / e3v is
    checked on the host before the first launch, ``check_record_statics``)."""
    e3 = sub(zw[k + 1], zw[k])
    if k == kb[j, i]:
        e3 = e3_part[j, i]
    return mul(mul(M_F64(x[k, j, i]), e_h[j, i]), e3)


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def w_continuity_record_column(j, i, u, v, e2u, e1v, kbu, e3u, kbv, e3v, zw, area, nlev, w):
    """w_continuity_column of a loaded record: the face fluxes (face_fluxes, v1.5 W2) are formed where they are read
    from the slot's float32 u, v and the step statics (no flux array is allocated), then the same level arithmetic
    (``_continuity_level``) and the one division per point."""
    K = u.shape[0]
    nl = nlev[j, i]
    a = area[j, i]
    c = 0.0
    for kk in range(K):
        k = K - 1 - kk
        fu_w = 0.0
        fv_s = 0.0
        if i >= 1:
            fu_w = _face_flux(u, e2u, kbu, e3u, zw, k, j, i - 1)
        if j >= 1:
            fv_s = _face_flux(v, e1v, kbv, e3v, zw, k, j - 1, i)
        fu = _face_flux(u, e2u, kbu, e3u, zw, k, j, i)
        fv = _face_flux(v, e1v, kbv, e3v, zw, k, j, i)
        c = _continuity_level(kk, k, c, fu, fv, fu_w, fv_s, j, i, nl)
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
            w[k, j, i] = _fix_point(w[k, j, i], k, nl, Hs, d[k, j, i], w0)
        else:
            w[k, j, i] = 0.0


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _fix_point(wk, k, nl, Hs, dk, w0):
    """w - correction at level k of a wet column (shared by both in-place surface fixes)."""
    c = 0.0
    if k <= nl:
        c = _fix_correction(Hs, dk, w0)
    return sub(wk, c)


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def surface_fix_record_column_inplace(j, i, w, zw, e3b, nlev):
    """surface_fix_column_inplace with d and H of the column formed from the step statics where they are read
    (no d / H array is allocated): H = column_depth = zw[nlev - 1] + e3b (one addition, wet columns), d[k] =
    interface_depth = zw[k] for k < nlev, H at k >= nlev (v1.5 W6)."""
    K1 = w.shape[0]
    nl = nlev[j, i]
    if nl <= 0:
        for k in range(K1):
            w[k, j, i] = 0.0
        return
    w0 = w[0, j, i]
    Hs = add(zw[nl - 1], e3b[j, i])
    for k in range(K1):
        dk = Hs
        if k < nl:
            dk = zw[k]
        w[k, j, i] = _fix_point(w[k, j, i], k, nl, Hs, dk, w0)


# ================================================================================ W kernels (one thread per column)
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


@cuda.jit(fastmath=False, lto=False, cache=True)
def _w_record_kernel(u, v, w_up, e2u, e1v, area, zw, e3b, kbu, e3u, kbv, e3v, nlev, from_file, fixw, w):
    """The W kernel of ``load_record`` (MERGE_SPEC v1.50 RT5, RT9; v1.47 DM3 last sentence): one thread per (j, i)
    column; the GPU ``w_at_seam`` of a loaded record into the ring slot's w, with the column functions above:
    CONTINUITY = w_continuity_record_column + w_mask_column, FILE = w_file_column (w_up = the FILE staging array),
    then for FIXW the surface fix. Reads only the slot, the staging array and the uploaded step statics."""
    t = cuda.grid(1)
    nx = area.shape[1]
    if t >= area.shape[0] * nx:
        return
    j = t // nx
    i = t % nx
    if from_file != 0:
        w_file_column(j, i, w_up, nlev, w)
    else:
        w_continuity_record_column(j, i, u, v, e2u, e1v, kbu, e3u, kbv, e3v, zw, area, nlev, w)
        w_mask_column(j, i, w, nlev, w)
    if fixw != 0:
        surface_fix_record_column_inplace(j, i, w, zw, e3b, nlev)


# ================================================================================ signatures and the scan twin (FK11)
def _arr(dt, nd=1):
    from numba import types as nt
    return nt.Array(dt, nd, "C")


def static_types():
    """(search, cgrid) argument types of the grid statics, in the order of the kernels' argument lists."""
    from numba import types as nt
    i4, i8, f8 = nt.int32, nt.int64, nt.float64
    # gh_offsets, gh_node_ids, cell_size, lon_min, lat_min, gnx, gny, wrap_lon, far_rows, nodes_lon, nodes_lat,
    # node_xyz, node_to_elems, node_to_elems_count, elem_nodes
    search = (_arr(i4), _arr(i4), f8, f8, f8, i8, i8, nt.boolean, i8, _arr(f8), _arr(f8), _arr(f8, 2), _arr(i4, 2),
              _arr(i4), _arr(i4, 2))
    # corners, elem_ji, nlev_e, nx, e2u_f, e1v_f, area_f, zw, e3b_f, kbu_f, e3u_f, kbv_f, e3v_f, nlev_raster
    cgrid = (_arr(i4, 2), _arr(i8, 2), _arr(i4), i8, _arr(f8), _arr(f8), _arr(f8), _arr(f8), _arr(f8), _arr(i4),
             _arr(f8), _arr(i4), _arr(f8), _arr(i4))
    return search, cgrid


def table_types():
    """Argument types of the PW5 tables (node_sc, elem_geom, elem_n), in the order of the kernels' argument lists
    (after the search statics, before the C-grid statics)."""
    from numba import types as nt
    return (_arr(nt.float64, 2), _arr(nt.float64, 2), _arr(nt.int32))


def find_kernel_signature():
    from numba import types as nt
    search, _ = static_types()
    return (_arr(nt.float64), _arr(nt.float64), _arr(nt.int64)) + search + table_types()


def kernel_signatures():
    """{kernel name: (argument types,)} of the W kernels as the host functions of ``_wdev`` launch them, and of the PW5
    table kernels as ``parcels.gpu.cuda._parity.PW5Tables`` launches them."""
    from numba import types as nt
    f8, f4, i4, i8 = nt.float64, nt.float32, nt.int32, nt.int64
    a3, a2, n2 = _arr(f8, 3), _arr(f8, 2), _arr(i4, 2)
    return {
        # nodes_lat, node_sc
        "_pw5_node_kernel": ((_arr(f8), a2),),
        # elem_nodes, nodes_lon, nodes_lat, elem_geom, elem_n
        "_pw5_elem_kernel": ((n2, _arr(f8), _arr(f8), a2, _arr(i4)),),
        "_w_continuity_kernel": ((a3, a3, a2, n2, a3),),
        "_w_surface_fix_kernel": ((a3, a3, a2, n2, a3, a3),),
        "_w_seam_continuity_kernel": ((a3, a3, a2, n2, i8, a3),),
        # w_up float32 (the stored file W, widened once) or float64 (a forcing value, v1.5 W9, OPEN-77 (a))
        "_w_seam_file_kernel": ((_arr(f4, 3), a3, a2, n2, i8, a3), (_arr(f8, 3), a3, a2, n2, i8, a3)),
        # u, v, w_up (slot / staging, float32), e2u, e1v, area, zw, e3b, kbu, e3u, kbv, e3v, nlev, from_file, fixw, w
        "_w_record_kernel": ((_arr(f4, 3), _arr(f4, 3), _arr(f4, 3), a2, a2, a2, _arr(f8, 1), a2, n2, a2, n2, a2, n2,
                              i8, i8, a3),),
    }


def scan_twin_ptx(kernel_name, argtypes):
    """FK11 (1): the PTX of ``kernel_name`` (``_find_elements_kernel``, a W or PW5 kernel of this module) compiled from
    the same source with the options of its production dispatcher (AC1, MM1), with every ``_mathfn`` wrapper replaced by an
    external device function (``cuda.declare_device``, no body), so no libdevice transcendental body enters the text.
    Every device function of this module is rebuilt from its own code object over one twin globals dict (``_twin``);
    the ``_rn`` helpers are kept (their libdevice bodies are the rounded instructions the scan must see)."""
    import sys

    from . import _twin

    me = sys.modules[__name__]
    prod = getattr(me, kernel_name, None)
    if prod is None or not hasattr(prod, "targetoptions") or prod.targetoptions.get("device"):
        raise ValueError(f"scan_twin_ptx: {kernel_name!r} is not a kernel of {__name__}")
    return _twin.twin_ptx(kernel_name, argtypes, prod, [_twin.dispatcher_unit(me)])
