# The device functions below are a port (operand for operand, MERGE_SPEC v1.48 FK3, FK6) of the fork's CPU step
# (src/parcels/gpu/step/_cpu.py, _cgrid.py, _search.py), which is itself a copy of KELP (CliDyn/kelp) files
# kelp/numerics/nemo_cgrid.py, kelp/numerics/integrators.py, kelp/core/mesh.py and kelp/core/geometry.py, as installed
# in the oracle environment: kelp-tracker 1.1.0, git commit e72e3b76f5463d13eb1ee9081c89236b6356ac91. KELP's licence
# follows.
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
"""Parity-path device code of the KELP step (MERGE_SPEC v1.48 FK1-FK11, v1.62 BH4).

Every float64 multiply, add, subtract, divide and square root goes through ``_rn`` (FK10); every transcendental
through ``_mathfn`` (FK8, referenced as ``M.<f>`` so that the scan twin can swap the module, FK11 (1)). Each line keeps
the CPU expression as a comment where the port is not obvious. Device functions call each other by bare global name
(one module), so ``scan_twin`` can rebuild the whole call tree with the twin's transcendental module.

Searches (FK6): ``_nearest_node`` (KELP's exact grid-hash nearest node, ``_grid_hash_nearest_exact``) and
``_containing_element`` (``_find_containing_element_local``) are separate device functions, reused by the step kernel
and ``_find_elements_kernel`` (and later the Phase 6 sampler, v1.31 TR4).

Importing this module compiles nothing and creates no CUDA context (v1.53 CX2).
"""
from __future__ import annotations

import importlib
import types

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
def _cap_extents(lon_p, lat_p, lon_n, lat_n):
    lat_pr = mul(lat_p, DEG2RAD)
    lat_nr = mul(lat_n, DEG2RAD)
    # np.sin(lat_pr) * np.sin(lat_nr) + np.cos(lat_pr) * np.cos(lat_nr) * np.cos((lon_p - lon_n) * DEG2RAD)
    cosd = add(mul(M.sin(lat_pr), M.sin(lat_nr)),
               mul(mul(M.cos(lat_pr), M.cos(lat_nr)), M.cos(mul(sub(lon_p, lon_n), DEG2RAD))))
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
                          nodes_lon, nodes_lat):
    theta_deg, ext_lon = _cap_extents(lon_p, lat_p, nodes_lon[node], nodes_lat[node])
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
                  nodes_lon, nodes_lat, node_xyz, far_rows):
    """_search._grid_hash_nearest_exact (the batch path's exact mode, ``mesh.exact_nearest`` True)."""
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
                                     nodes_lon, nodes_lat)
        if code == 0:
            return best
        theta_deg, _ext = _cap_extents(lon_p, lat_p, nodes_lon[best], nodes_lat[best])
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
                                         wrap_lon, nodes_lon, nodes_lat)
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
@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _bary_inside(px, py, ax, ay, bx, by, cx, cy):
    """_barycentric_weights_tri, then np.all(w >= _BARY_EPS)."""
    # (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
    denom = add(mul(sub(by, cy), sub(ax, cx)), mul(sub(cx, bx), sub(ay, cy)))
    if abs(denom) < AREA_TOL:
        return -1.0 >= BARY_EPS
    w1 = div(add(mul(sub(by, cy), sub(px, cx)), mul(sub(cx, bx), sub(py, cy))), denom)
    w2 = div(add(mul(sub(cy, ay), sub(px, cx)), mul(sub(ax, cx), sub(py, cy))), denom)
    w3 = sub(sub(1.0, w1), w2)
    return w1 >= BARY_EPS and w2 >= BARY_EPS and w3 >= BARY_EPS


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _polygon_contains(lon_n, lat_n, n, lon_p, lat_p):
    """_polygon_contains_bool with _project_to_local_xy, on the first n (3 or 4) entries of lon_n, lat_n."""
    if n < 3:
        return False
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
    dlon_p = sub(_pymod(add(sub(lon_p, lon0), 180.0), 360.0), 180.0)
    dlat_p = sub(lat_p, lat0)
    px = mul(mul(mul(dlon_p, DEG2RAD), R_EARTH), cos_lat0)
    py = mul(mul(dlat_p, DEG2RAD), R_EARTH)
    if n == 3:
        return _bary_inside(px, py, xs[0], ys[0], xs[1], ys[1], xs[2], ys[2])
    for i in range(1, n - 1):
        if _bary_inside(px, py, xs[0], ys[0], xs[i], ys[i], xs[i + 1], ys[i + 1]):
            return True
    return False


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _element_contains(c, lon_p, lat_p, elem_nodes, nodes_lon, nodes_lat):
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
        return False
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
    dlon_p = sub(_pymod(add(sub(lon_p, lon_ref), 180.0), 360.0), 180.0)
    if dlon_p > dmax or dlon_p < dmin:
        return False
    if lat_p > lmax or lat_p < lmin:
        return False
    return _polygon_contains(lon_n, lat_n, n, lon_p, lat_p)


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _containing_element(lon_p, lat_p, nn_node, node_to_elems, node_to_elems_count, elem_nodes, nodes_lon,
                        nodes_lat):
    """_find_containing_element_local: (element, found)."""
    count = int(node_to_elems_count[nn_node])
    if count == 0:
        return -1, False
    for k in range(count):
        c = int(node_to_elems[nn_node, k])
        if c < 0:
            continue
        if _element_contains(c, lon_p, lat_p, elem_nodes, nodes_lon, nodes_lat):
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
                if _element_contains(c, lon_p, lat_p, elem_nodes, nodes_lon, nodes_lat):
                    return c, True
    return -1, False


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _find(lon_p, lat_p, gh_offsets, gh_node_ids, cell_size, lon_min, lat_min, gnx, gny, wrap_lon, far_rows,
          nodes_lon, nodes_lat, node_xyz, node_to_elems, node_to_elems_count, elem_nodes):
    """find_nearest_nodes then find_containing_elements for one point: (nearest node, element or -1, found)."""
    nn = _nearest_node(lon_p, lat_p, gh_offsets, gh_node_ids, cell_size, lon_min, lat_min, gnx, gny, wrap_lon,
                       nodes_lon, nodes_lat, node_xyz, far_rows)
    e, ok = _containing_element(lon_p, lat_p, nn, node_to_elems, node_to_elems_count, elem_nodes, nodes_lon,
                                nodes_lat)
    if not ok:
        e = -1
    return nn, e, ok


@cuda.jit(fastmath=False, lto=False, cache=True)
def _find_elements_kernel(lon, lat, out, gh_offsets, gh_node_ids, cell_size, lon_min, lat_min, gnx, gny, wrap_lon,
                          far_rows, nodes_lon, nodes_lat, node_xyz, node_to_elems, node_to_elems_count, elem_nodes):
    t = cuda.grid(1)
    if t >= lon.shape[0]:
        return
    nn, e, ok = _find(lon[t], lat[t], gh_offsets, gh_node_ids, cell_size, lon_min, lat_min, gnx, gny, wrap_lon,
                      far_rows, nodes_lon, nodes_lat, node_xyz, node_to_elems, node_to_elems_count, elem_nodes)
    out[t] = e if ok else -1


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
            node_to_elems, node_to_elems_count, elem_nodes, nodes_lon, nodes_lat, corners, elem_ji, nlev_e, nx,
            e2u_f, e1v_f, area_f, zw, e3b_f, kbu_f, e3u_f, kbv_f, e3v_f,
            uA, uB, uN, vA, vB, vN, wA, wB, wN, outer, alpha, beta, smode, salpha, sbeta):
    """_interp_nemo_cgrid_core (3-D, e2u / e1v present): (U, V, ds/dt, ok)."""
    if elem_hint >= 0:
        e = elem_hint
    else:
        e, in_dom = _containing_element(xp, yp, nn_node, node_to_elems, node_to_elems_count, elem_nodes,
                                        nodes_lon, nodes_lat)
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


@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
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
@cuda.jit(device=True, fastmath=False, lto=False, cache=True)
def _step_slot(p, eval_all, lon, lat, z, kelp_status, failure_reason, slot_state, elem,
               gh_offsets, gh_node_ids, cell_size, lon_min, lat_min, gnx, gny, wrap_lon, far_rows,
               nodes_lon, nodes_lat, node_xyz, node_to_elems, node_to_elems_count, elem_nodes,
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
                         far_rows, nodes_lon, nodes_lat, node_xyz, node_to_elems, node_to_elems_count, elem_nodes)
    s0 = _z_to_s(z0, e0, ok0, elem_ji, nx, nlev_raster, e3b_f, zw)
    ok = True
    # stage 1 at the start point, start element as the hint (np.where(ok0, e0, -1))
    hint0 = e0 if ok0 else -1
    U1, V1, W1, okn = _interp(lon0, lat0, s0, nn0, hint0, time_dir,
                              node_to_elems, node_to_elems_count, elem_nodes, nodes_lon, nodes_lat, corners, elem_ji,
                              nlev_e, nx, e2u_f, e1v_f, area_f, zw, e3b_f, kbu_f, e3u_f, kbv_f, e3v_f,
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
                           nodes_lon, nodes_lat, node_xyz, far_rows)
        U, V, W, okn = _interp(lon_s, lat_s, s_s, nn, -1, time_dir,
                               node_to_elems, node_to_elems_count, elem_nodes, nodes_lon, nodes_lat, corners,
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
                           nodes_lon, nodes_lat, node_xyz, far_rows)
        U, V, W, okn = _interp(lon_s, lat_s, s_s, nn, -1, time_dir,
                               node_to_elems, node_to_elems_count, elem_nodes, nodes_lon, nodes_lat, corners,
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
                           nodes_lon, nodes_lat, node_xyz, far_rows)
        U, V, W, okn = _interp(lon_s, lat_s, s_s, nn, -1, time_dir,
                               node_to_elems, node_to_elems_count, elem_nodes, nodes_lon, nodes_lat, corners,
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
                            far_rows, nodes_lon, nodes_lat, node_xyz, node_to_elems, node_to_elems_count, elem_nodes)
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
@cuda.jit(fastmath=False, lto=False, cache=True)
def _kelp_step_kernel(launch_list, list_offset, n_launch, eval_all, write_state, step_i,
                      particle_id, lon, lat, z, kelp_status, failure_reason, slot_state, elem, state,
                      gh_offsets, gh_node_ids, cell_size, lon_min, lat_min, gnx, gny, wrap_lon, far_rows,
                      nodes_lon, nodes_lat, node_xyz, node_to_elems, node_to_elems_count, elem_nodes,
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


_HOOKED: dict = {}


def _null_cache(disp):
    """A per-process variant (hook kernel, scan twin) must never be loaded from or saved to the on-disk cache under
    the name of another variant compiled from the same source lines."""
    try:
        from numba.core.caching import NullCache
        disp._cache = NullCache()
    except Exception:  # pragma: no cover - attribute layout of numba-cuda
        pass
    return disp


def hooked_kernel(bio_hook):
    """BH4: the step kernel variant calling ``bio_hook`` (a cuda.jit(device=True) function), cached per hook."""
    k = _HOOKED.get(id(bio_hook))
    if k is not None and k[0] is bio_hook:
        return k[1]
    g = dict(globals())
    g["_bio_hook"] = bio_hook
    src = _kelp_step_kernel_hooked
    fn = types.FunctionType(src.__code__, g, "_kelp_step_kernel_hooked", src.__defaults__, src.__closure__)
    disp = _null_cache(cuda.jit(fastmath=False, lto=False, cache=True)(fn))
    _HOOKED[id(bio_hook)] = (bio_hook, disp)
    return disp



# ================================================================================ signatures and the scan twin (FK11)
def _arr(dt, nd=1):
    from numba import types as nt
    return nt.Array(dt, nd, "C")


def _static_types():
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


def step_kernel_signature(record_dtype):
    """Argument types of ``_kelp_step_kernel`` for float64 (parity API) or float32 (run path) u, v records; w is
    float64 on both (OPEN-53)."""
    from numba import types as nt
    i1, u1, i4, i8, f8 = nt.int8, nt.uint8, nt.int32, nt.int64, nt.float64
    rec = nt.float64 if record_dtype == "float64" else nt.float32
    search, cgrid = _static_types()
    head = (_arr(i4), i8, i8, i8, i8, i8, _arr(i8), _arr(f8), _arr(f8), _arr(f8), _arr(i1), _arr(i1), _arr(u1),
            _arr(i4), _arr(i4))
    recs = (_arr(rec),) * 6 + (_arr(f8),) * 3
    scal = (i8, f8, f8) + (i8,) * 4 + (f8,) * 8 + (f8, f8)
    diag = (nt.boolean, _arr(f8), _arr(f8), _arr(f8))
    return head + search + cgrid + recs + scal + diag


def find_kernel_signature():
    from numba import types as nt
    search, _ = _static_types()
    return (_arr(nt.float64), _arr(nt.float64), _arr(nt.int64)) + search


_TWIN_EXTERNALS = (("cos", "float64(float64)"), ("sin", "float64(float64)"), ("acos", "float64(float64)"),
                   ("asin", "float64(float64)"), ("log", "float64(float64)"), ("fmod", "float64(float64, float64)"))


def scan_twin_ptx(kernel_name, argtypes):
    """FK11 (1): the PTX of ``kernel_name`` compiled from the same source and options (fastmath off, no LTO), with
    every ``_mathfn`` wrapper replaced by an external device function (``cuda.declare_device``, no body), so no
    libdevice transcendental body enters the text. Every device function of this module is rebuilt from its own
    code object over one twin globals dict; the ``_rn`` helpers are kept (their libdevice bodies are the rounded
    instructions the scan must see)."""
    from numba.cuda.dispatcher import CUDADispatcher

    from . import _context

    _context.ensure_live_context()          # compile_ptx reads the current device (see _context)
    twin_m = types.ModuleType("parcels_gpu_cuda_mathfn_twin")
    for name, sig in _TWIN_EXTERNALS:
        setattr(twin_m, name, cuda.declare_device(f"parcels_twin_ext_{name}", sig))
    g = dict(globals())
    g["M"] = twin_m
    kernel_fn = None
    for name, obj in list(globals().items()):
        if not isinstance(obj, CUDADispatcher) or getattr(obj.py_func, "__module__", None) != __name__:
            continue
        f = obj.py_func
        fn = types.FunctionType(f.__code__, g, f.__name__, f.__defaults__, f.__closure__)
        if obj.targetoptions.get("device"):
            g[name] = _null_cache(cuda.jit(device=True, fastmath=False, lto=False, cache=True)(fn))
        elif name == kernel_name:
            kernel_fn = fn
    if kernel_fn is None:
        raise ValueError(f"scan_twin_ptx: {kernel_name!r} is not a kernel of {__name__}")
    ptx, _resty = cuda.compile_ptx(kernel_fn, tuple(argtypes), device=False, fastmath=False)
    return ptx
