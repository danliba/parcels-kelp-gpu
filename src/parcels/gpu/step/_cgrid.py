# The interpolation kernel of this module is copied from KELP (CliDyn/kelp), file kelp/numerics/nemo_cgrid.py
# (``_nemo_cgrid_e3face``, ``_interp_nemo_cgrid_core``, ``_loop_interp_nemo_cgrid``), as installed in the oracle
# environment: kelp-tracker 1.1.0, git commit e72e3b76f5463d13eb1ee9081c89236b6356ac91, and the constants from
# kelp/core/geometry.py. KELP's licence follows.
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
"""Exact Arakawa C-grid interpolation of the KELP 3-D step (Delandmeter and van Sebille 2019; KELP
``_interp_nemo_cgrid_core``), Numba ``@njit`` CPU, MERGE_SPEC v1.24 K4/K5/K10.

The kernel is KELP's, verbatim: cell search around the nearest node, exact bilinear inverse with partial bottom cells,
face fluxes with e2u / e1v widths, ``ds/dt`` in levels per second. Math mode (v1.17 M1-M5): no ``fastmath``, no FMA
contraction, KELP's operation order; ``np.cos`` inside the kernel is Numba's (libm), as in KELP. Never imports ``kelp``.
"""
from __future__ import annotations

import numpy as np
from numba import njit, prange

from ._search import DEG2RAD, _find_containing_element_local

METERS_PER_DEG_LAT = 111120.0    # m/deg = 1852 x 60 (kelp/core/geometry.py; K3, MERGE_SPEC v1.4)


# ---------------------------------------------------------------------------
# Exact Arakawa C-grid u/v (Delandmeter & van Sebille 2019; NEMO, 2-D).
# The element is a T-cell with F-point corners SW, SE, NE, NW; the field is
# the full face raster (u on the east face, v on the north face of T(j,i)),
# flattened to ``(ny*nx,)``.  The normal flux through each cell edge is the
# face velocity times the edge length; inside the cell the logical velocity
# is linear along its own axis, d(xi)/dt = ((1-xi)U0 + xi U1)/detJ, which
# keeps the interpolated field divergence-free where the face fluxes are, and
# zero-normal-flow through land faces.
# ---------------------------------------------------------------------------
@njit(cache=True)
def _nemo_cgrid_e3face(zw, kb_f, e3_f, f, k):
    """Thickness of face ``f`` at level ``k``: the reference layer, or the
    face's one partial level ``kb_f[f]`` (zps) with thickness ``e3_f[f]``."""
    if k == kb_f[f]:
        return e3_f[f]
    return zw[k + 1] - zw[k]


@njit(cache=True)
def _interp_nemo_cgrid_core(xp, yp, zp, nn_node, elem_hint, time_dir,
                       node_to_elems, node_to_elems_count, elem_nodes,
                       nodes_lon, nodes_lat, nemo_cgrid_corners, nemo_cgrid_ji, nemo_cgrid_nlev, nx,
                       e2u_f, e1v_f, area_f, zw, e3b_f, kbu_f, e3u_f, kbv_f, e3v_f,
                       u_f, v_f, w_f):
    """C-grid u/v(/w) at one point; ``u_f``/``v_f`` are ``(ny*nx,)`` face
    rasters, or ``(K*ny*nx,)`` layer-wise with ``zw`` (K+1 interfaces) given.

    3-D (``zw`` non-empty): ``zp`` is the FRACTIONAL LEVEL ``s = k + zeta``
    (level ``k = floor(s)``, ``zeta`` the fraction within the containing
    cell's own thickness; see :func:`nemo_cgrid3d_step`).  u/v are the 2-D formula
    on the faces of level ``k`` (constant within the level); ``w_f``
    ``((K+1)*ny*nx,)`` is linear in ``zeta``, and the third return value is
    ``ds/dt = ((1-zeta) w_k + zeta w_k+1) * area / (|detJ| e3cell)`` in levels
    per second: inside the cell ``dxi/dt = Uflux/Vol`` and ``dzeta/dt =
    Wflux/Vol`` with ``Vol = |detJ| e3cell``, so the field is non-divergent
    (up to float32 rounding of the stored rasters).  Partial bottom cells
    (zps): the column's bottom wet cell has thickness ``e3b_f``; a face's
    thickness at level ``k`` is the reference layer except at its one partial
    level (``kb*_f`` / ``e3*_f``, the model's ``e3u_0`` / ``e3v_0``), and the
    face fluxes are weighted by ``e3face/e3cell``.  ``s >= nlev`` (the floor)
    and the levels below are land: zero velocity, as dry columns are in 2-D.

    ``e2u_f``/``e1v_f`` are the model face widths (same raster; empty = absent):
    the fluxes are then ``u*e2u`` (W/E faces) and ``v*e1v`` (S/N faces), so the
    model's discrete continuity carries over (the Jacobian stays that of the
    local plane).  Without them the fluxes use plane edge lengths, each edge at
    the cosine of ITS OWN mean latitude.

    Returns ``(U, V, W, ok)`` in geographic m/s (east, north), consistent with
    the integrators' ``METERS_PER_DEG_LAT`` metric (``W``: see above).
    """
    if elem_hint >= 0:
        e = int(elem_hint)
    else:
        e, in_dom = _find_containing_element_local(
            xp, yp, nn_node, node_to_elems, node_to_elems_count,
            elem_nodes, nodes_lon, nodes_lat)
        if not in_dom:
            return 0.0, 0.0, 0.0, False
    if nemo_cgrid_nlev[e] <= 0:
        # dry-ring cell: zero velocity (land, as in Parcels)
        return 0.0, 0.0, 0.0, True
    j = int(nemo_cgrid_ji[e, 0])
    i = int(nemo_cgrid_ji[e, 1])
    kz = 0
    nynx = 0
    fW = 1.0; fE = 1.0; fS = 1.0; fN = 1.0
    e3c = 1.0
    if zw.shape[0] > 0:
        nynx = area_f.shape[0]
        if zp >= nemo_cgrid_nlev[e]:
            return 0.0, 0.0, 0.0, True
        kz = min(max(int(np.floor(zp)), 0), zw.shape[0] - 2)
        c = j * nx + i
        e3c = zw[kz + 1] - zw[kz]
        if kz == nemo_cgrid_nlev[e] - 1:
            e3c = e3b_f[c]
        fW = _nemo_cgrid_e3face(zw, kbu_f, e3u_f, c - 1, kz) / e3c
        fE = _nemo_cgrid_e3face(zw, kbu_f, e3u_f, c, kz) / e3c
        fS = _nemo_cgrid_e3face(zw, kbv_f, e3v_f, c - nx, kz) / e3c
        fN = _nemo_cgrid_e3face(zw, kbv_f, e3v_f, c, kz) / e3c
    ko = kz * nynx
    uW = u_f[ko + j * nx + i - 1]
    uE = u_f[ko + j * nx + i]
    vS = v_f[ko + (j - 1) * nx + i]
    vN = v_f[ko + j * nx + i]
    M = METERS_PER_DEG_LAT
    cosl = np.cos(yp * DEG2RAD)
    px = np.empty(4); py = np.empty(4)
    for k in range(4):
        nd = int(nemo_cgrid_corners[e, k])
        px[k] = (((nodes_lon[nd] - xp + 180.0) % 360.0) - 180.0) * cosl * M
        py[k] = (nodes_lat[nd] - yp) * M
    # closed-form bilinear inverse of the point (0, 0) (Parcels v4)
    a0 = px[0]; a1 = px[1] - px[0]; a2 = px[3] - px[0]
    a3 = px[0] - px[1] + px[2] - px[3]
    b0 = py[0]; b1 = py[1] - py[0]; b2 = py[3] - py[0]
    b3 = py[0] - py[1] + py[2] - py[3]
    scale = max(abs(a1), abs(a2), abs(b1), abs(b2), 1e-30)
    aa = a3 * b2 - a2 * b3
    bb = a3 * b0 - a0 * b3 + a1 * b2 - a2 * b1
    cc = a1 * b0 - a0 * b1
    eta = 0.0
    if abs(aa) < 1e-12 * scale * scale:
        if abs(bb) < 1e-300:
            return 0.0, 0.0, 0.0, False
        eta = -cc / bb
    else:
        disc = bb * bb - 4.0 * aa * cc
        if disc < 0.0:
            disc = 0.0
        sq = np.sqrt(disc)
        r1 = (-bb + sq) / (2.0 * aa)
        r2 = (-bb - sq) / (2.0 * aa)
        d1 = max(0.0, -r1, r1 - 1.0)       # distance outside [0, 1]
        d2 = max(0.0, -r2, r2 - 1.0)
        eta = r1 if d1 <= d2 else r2
    eta = min(max(eta, 0.0), 1.0)
    den = a1 + a3 * eta
    den2 = b1 + b3 * eta
    if abs(den) >= abs(den2):
        xi = (0.0 - a0 - a2 * eta) / den
    else:
        xi = (0.0 - b0 - b2 * eta) / den2
    xi = min(max(xi, 0.0), 1.0)
    # edge lengths and normal fluxes (positive towards +xi / +eta)
    if e2u_f.shape[0] > 0:
        U0 = fW * uW * e2u_f[j * nx + i - 1]; U1 = fE * uE * e2u_f[j * nx + i]
        V0 = fS * vS * e1v_f[(j - 1) * nx + i]; V1 = fN * vN * e1v_f[j * nx + i]
    else:
        # true edge lengths: each edge at the cosine of its mean latitude
        L = np.empty(4)
        for k in range(4):
            na = int(nemo_cgrid_corners[e, k]); nb = int(nemo_cgrid_corners[e, (k + 1) % 4])
            dl = ((nodes_lon[nb] - nodes_lon[na] + 180.0) % 360.0) - 180.0
            cm = np.cos(0.5 * (nodes_lat[na] + nodes_lat[nb]) * DEG2RAD)
            L[k] = np.hypot(dl * cm * M, (nodes_lat[nb] - nodes_lat[na]) * M)
        # edges: 0 = S (c0-c1), 1 = E (c1-c2), 2 = N (c2-c3), 3 = W (c3-c0)
        U0 = fW * uW * L[3]; U1 = fE * uE * L[1]; V0 = fS * vS * L[0]; V1 = fN * vN * L[2]
    dxdxi = (1.0 - eta) * a1 + eta * (px[2] - px[3])
    dydxi = (1.0 - eta) * b1 + eta * (py[2] - py[3])
    dxdeta = (1.0 - xi) * a2 + xi * (px[2] - px[1])
    dydeta = (1.0 - xi) * b2 + xi * (py[2] - py[1])
    det = dxdxi * dydeta - dxdeta * dydxi
    adet = abs(det)                       # either index-space handedness
    if adet < 1e-12 * scale * scale:
        return 0.0, 0.0, 0.0, False
    dxi = ((1.0 - xi) * U0 + xi * U1) / adet
    deta = ((1.0 - eta) * V0 + eta * V1) / adet
    U = dxdxi * dxi + dxdeta * deta
    V = dydxi * dxi + dydeta * deta
    W = 0.0
    if w_f.shape[0] > 0:
        zeta = min(max(zp - kz, 0.0), 1.0)
        W = ((1.0 - zeta) * w_f[ko + j * nx + i]
             + zeta * w_f[ko + nynx + j * nx + i]) * area_f[j * nx + i] / (adet * e3c)
    return time_dir * U, time_dir * V, time_dir * W, True


@njit(parallel=True, cache=True)
def _loop_interp_nemo_cgrid(P, alive_mask, lons, lats, zs, nn_nodes, elems, time_dir,
                       node_to_elems, node_to_elems_count, elem_nodes,
                       nodes_lon, nodes_lat, nemo_cgrid_corners, nemo_cgrid_ji, nemo_cgrid_nlev, nx,
                       e2u_f, e1v_f, area_f, zw, e3b_f, kbu_f, e3u_f, kbv_f, e3v_f,
                       u_f, v_f, w_f, U, V, W, ok):
    for i in prange(P):
        if not alive_mask[i]:
            continue
        u, v, w, success = _interp_nemo_cgrid_core(
            lons[i], lats[i], zs[i], int(nn_nodes[i]), int(elems[i]), time_dir,
            node_to_elems, node_to_elems_count, elem_nodes, nodes_lon,
            nodes_lat, nemo_cgrid_corners, nemo_cgrid_ji, nemo_cgrid_nlev, nx, e2u_f, e1v_f,
            area_f, zw, e3b_f, kbu_f, e3u_f, kbv_f, e3v_f, u_f, v_f, w_f)
        U[i] = u
        V[i] = v
        W[i] = w
        ok[i] = success
